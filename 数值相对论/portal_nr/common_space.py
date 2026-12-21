"""One vacuum exterior, two parallel equal mouths. Coordinates use h, h/c.

The two centres in the reference lab are (sigma*b/2, 0, sigma*(d/2-v*T)).
sigma=+1 is collar x>0. The same transverse axes are used at both mouths.
At the inner disk we continue to the opposite bank at the *same local*
axial coordinate and tau. This is a change of charts, not an impulse.
"""
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class Pair:
    R:float=2.
    a:float=.3
    b:float=2.
    d:float=4.
    v:float=.5
    def __post_init__(self):
        if not all(map(math.isfinite,(self.R,self.a,self.b,self.d,self.v))):
            raise ValueError('nonfinite pair')
        if not (self.R>self.a>0 and 0<self.b<2*self.R and 0<=self.v<1):
            raise ValueError('requires positive transverse offset < diameter, 0<=v<1, R>a>0')
        if self.W<=math.pi/2:raise ValueError('intersecting initial mouths')
    @property
    def h(self):return 2*self.a/math.pi
    @property
    def gamma(self):return 1./math.sqrt((1.-self.v)*(1.+self.v))
    @property
    def W(self):return self.d/(2*self.h*self.gamma)
    @property
    def B(self):return self.b/self.h
    @property
    def contact(self):return (self.d*.5-self.a/self.gamma)/self.v if self.v else math.inf
    @property
    def center_time(self):return self.d/(2*self.v) if self.v else math.inf
    @property
    def contact_tau(self):return (self.W-math.pi/2)/self.v if self.v else math.inf
    def gap(self,T):
        # T is laboratory ct in metres at the two inward-facing surfaces.
        return 2*self.v*(self.contact-T) if self.v else self.d-2*self.a
    def rim_events(self,T):
        y=math.sqrt((self.R-.5*self.b)*(self.R+.5*self.b))
        z=self.gap(T)/2
        return np.array([[[0.,y,s*z],[0.,-y,s*z]] for s in (-1,1)])
    def boost(self,sigma):
        # d(lab)/d(local). Inverse is boost(-sigma).
        s=np.asarray(sigma)
        m=np.broadcast_to(np.eye(4),s.shape+(4,4)).copy()
        m[...,0,0]=m[...,3,3]=self.gamma
        m[...,0,3]=m[...,3,0]=-s*self.gamma*self.v
        return m
    def event(self,sigma,tau,x,y,xi):
        """Local rest-chart event in h units -> lab four-vector in metres."""
        a=np.stack(np.broadcast_arrays(tau,x,y,xi),axis=-1)
        out=np.einsum('...ij,...j->...i',self.boost(sigma),a)*self.h
        out[...,1]+=np.asarray(sigma)*self.b/2
        out[...,3]+=np.asarray(sigma)*self.d/2
        return out

def transform_table(position_jac,second):
    """Inverse differential and contracted flat-coordinate connections."""
    I=np.linalg.inv(position_jac)
    if np.any(np.linalg.det(position_jac)<=0.) or not np.all(I[:,0,0]>abs(I[:,0,1])):
        raise ValueError('time map lost its spacelike foliation')
    C=np.einsum('nka,nabc->nkbc',I,second)
    return np.ascontiguousarray(np.concatenate((I.reshape(-1,4),C[:,:,0,0][:,:1],
        C[:,0,0,1:2],C[:,0,1,1:2],C[:,1,0,0:1],C[:,1,0,1:2],C[:,1,1,1:2]),axis=1))

class Layout:
    """Cell-centred common vacuum, with separate two-row halos at both disk cuts.

    Pitch is selected to put both cuts on cell faces and their transverse
    separation on an integer number of cells. No interpolation across a disk.
    """
    def __init__(self,pair,pitch=.50,pad=8.,cut=2.95):
        W,B,D=pair.W,pair.B,pair.R/pair.h
        self.pair=pair
        if not (math.isfinite(pitch) and 0<pitch<=.6 and pad>6.):raise ValueError('bad exterior resolution')
        # Pick an even count so the symmetry plane is always a cell face.
        self.jump=max(2,2*math.ceil(B/(2*pitch)))
        self.hx=h=B/self.jump
        half=math.ceil(W/pitch)
        self.hw=k=W/half
        if not cut>math.pi/2+2*max(h,k):raise ValueError('vacuum stencil reaches the material')
        self.cut=cut
        m,n,r=math.ceil((D+B/2+pad)/h),math.ceil((D+pad)/h),math.ceil(pad/k)
        self.shape=(2*m,2*n,2*(r+half)+8)
        self.N=math.prod(self.shape)
        if 20*self.N>=2**31 or self.N>5_000_000:raise ValueError('short-run vacuum exceeds index or memory budget')
        self.x=(np.arange(2*m)-m+.5)*h
        self.y=(np.arange(2*n)-n+.5)*h
        # [left interior | 2 ghosts][2 ghosts | bridge | 2 ghosts][2 ghosts | right]
        self.cuts=(r,r+4+2*half)
        self.w=(np.r_[np.arange(-half-r,-half+2),np.arange(-half-2,half+2),
                         np.arange(half-2,half+r)]+.5)*k
        physical=np.ones(len(self.w),bool)
        for c in self.cuts:physical[c:c+4]=False
        self.physical=physical
        dist=[]
        for s in (-1,1):
            rho=np.hypot(self.x[:,None]-s*B/2,self.y)
            dist.append(np.hypot((rho-D)[:,:,None],self.w-s*W))
        d=np.minimum(*dist)
        live=np.broadcast_to(physical,self.shape).copy()
        live[:2]=live[-2:]=False
        live[:,:2]=live[:,-2:]=False
        live[:,:,:2]=live[:,:,-2:]=False
        self.active=np.flatnonzero(live&(d>=cut))
        self.donors=np.flatnonzero(live&(d<cut)&(d>=cut-2*max(h,k)))
        guard=live.copy()
        guard[4:-4,4:-4,4:-4]=False
        self.guard=np.flatnonzero(guard)
        self.inner_sign=np.where(dist[0].ravel()[self.donors]<dist[1].ravel()[self.donors],-1,1)
        self.halo=self._halos()

    def _halos(self):
        ranges=[]
        for s,c in zip((-1,1),self.cuts):
            other=self.cuts[int(s<0)]
            i,j,l=np.indices((*self.shape[:2],4)).reshape(3,-1)
            dst=np.ravel_multi_index((i,j,c+l),self.shape)
            through=(self.x[i]-s*self.pair.B/2)**2+self.y[j]**2<(self.pair.R/self.pair.h)**2
            z=np.where(through,other,c)+l+np.where(l<2,4,-4)
            src=np.ravel_multi_index((i-s*self.jump*through,j,z),self.shape)
            # For a virtual event on the target side, find the matching
            # source lab displacement: L(-s) * inverse(L(s)).
            A=self.pair.boost(-s)
            J=np.where(through[:,None,None],A@A,np.eye(4))
            ranges.append((dst,src,J,through))
        return tuple(np.concatenate(t) for t in zip(*ranges))

    def anchor(self):
        i,j,k=np.unravel_index(self.donors,self.shape)
        s=self.inner_sign
        p=self.pair
        return ((1-s)//2,np.column_stack((self.x[i]-s*p.B/2,self.y[j],self.w[k]-s*p.W)))

    def stencil(self,sheet,xyz):
        # 4^3 fine-to-collar stencil with cut-specific ghost donors.
        s=1-2*np.asarray(sheet)
        x,y,z=xyz.T
        edge=np.where(s>0,self.cuts[1],self.cuts[0])
        pos=np.column_stack(((x+s*self.pair.B/2-self.x[0])/self.hx,
                            (y-self.y[0])/self.hx,z/self.hw-.5))
        off=np.floor(pos).astype(int)-1
        a=pos-off
        off[:,2]+=edge+4*(z>=0.)
        if np.any(off<0) or np.any(off+3>=self.shape):raise ValueError('exterior donor outside layout')
        w=np.stack((-(a-1)*(a-2)*(a-3)/6,a*(a-2)*(a-3)/2,
                    -a*(a-1)*(a-3)/2,a*(a-1)*(a-2)/6),axis=-1)
        return np.ravel_multi_index(off.T,self.shape),w
