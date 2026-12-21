"""A common spacelike clock, tensor jets and matter on the inward disk.

All time coordinates are lengths. The evolution coordinate s vanishes at
central first contact. Its rate equals d tau in the central plateau and
d T / gamma in the affine outer charts. Host m labels the mouth containing
an incoming branch (opposite to the incident material side). The exterior
at positive xi belongs to m=-1. The two lab branches are *different* images
of a continuous disk. Never average fields at equal lab array indices.
"""
import numpy as np
if __package__:
    from .common_space import Pair
    from .impact_throat import Throat
    from . import impact_geometry as geometry, impact_material as matter
else:
    from common_space import Pair
    from impact_throat import Throat
    import impact_geometry as geometry, impact_material as matter


def tensor(g,J):
    """Covariant rank two, J = d(source)/d(receiver)."""
    return J.swapaxes(-1,-2) @ g @ J


def pullback(g,dg,J,H=None):
    """Transform a full first jet. dg has derivative index first."""
    tmp=J.swapaxes(-1,-2)[...,None,:,:] @ dg @ J[...,None,:,:]
    out=np.einsum('...ik,...iab->...kab',J,tmp)
    if H is not None:
        extra=np.einsum('...ika,...ib->...kab',H,g@J)
        out+=extra+extra.swapaxes(-1,-2)
    return tensor(g,J),out


def inverse_jet(J,H):
    I=np.linalg.inv(J)
    return I,-np.einsum('...ij,...jkl,...ka,...lb->...iab',I,H,I,I,optimize=True)


def curve_jet(k,acc,J,H):
    """Push an affinely parametrized tangent and acceleration through d(new)/d(old)."""
    linear=(J@k[...,None])[...,0]
    quad=np.einsum('...ijk,...j,...k->...i',H,k,k)
    return linear,(J@acc[...,None])[...,0]+quad


def geodesic_acceleration(g,dg,k):
    """Compute -Gamma^a_bc k^b k^c directly from the received metric jet."""
    f=.5*np.einsum('...aij,...i,...j->...a',dg,k,k)
    f-=np.einsum('...iaj,...i,...j->...a',dg,k,k)
    return np.linalg.solve(g,f[...,None])[...,0]


def route_material(g,Q,v,w,coeff,sign,J,*,heat=None):
    """Change simultaneity at a material event and recompute phase momentum.

    The three invariant covectors carry the same labels on both charts.
    Velocities are coordinate velocities, P is dL/dv per label volume.
    """
    R=np.linalg.inv(Q)
    E=np.concatenate((-R@v[...,None],R),axis=-1)@J
    U=np.linalg.inv(E[...,1:])
    velocity=-(U@E[...,:1])[...,0]
    metric=tensor(g,J)
    phase=matter.evaluate(metric,U,velocity,np.asarray(w),np.asarray(coeff),np.asarray(sign),heat=heat)
    return metric,U,velocity,phase.p


class Atlas:
    """Untwisted b=R throat and its two inward laboratory overlaps."""
    def __init__(self,pair=Pair(),*,core=None,shoulder=None):
        self.pair=pair
        self.throat=Throat.from_pair(pair)
        self.core=.2*pair.a if core is None else float(core)
        self.shoulder=.6*pair.a if shoulder is None else float(shoulder)
        if not 0.<self.core<self.shoulder<pair.a:
            raise ValueError('need 0 < core < shoulder < a')
        self.F0=.5*(self.core+self.shoulder)
        self.at_contact=pair.gamma*(self.throat.contact+pair.v*self.F0)

    @classmethod
    def from_throat(cls,q,**kwargs):
        """Reconstruct the exterior while retaining the stored throat clock."""
        if not isinstance(q,Throat):
            raise TypeError('expected central Throat parameters')
        v=q.v/(1.+np.sqrt((1.-q.v)*(1.+q.v)))
        G=1./np.sqrt((1.-v)*(1.+v))
        p=Pair(R=q.R,a=q.a,b=q.b/2.,d=float(.5*q.d*G*(1.+v*v)),v=float(v))
        out=cls(p,**kwargs)
        out.throat=q
        out.at_contact=p.gamma*(q.contact+p.v*out.F0)
        return out

    def profile(self,xi):
        """Return F-F(0), F', F''. The integrated quintic is C^3."""
        x=np.asarray(xi,dtype=float)
        if not np.isfinite(x).all():
            raise ValueError('nonfinite throat coordinate')
        r=np.abs(x)
        h=self.shoulder-self.core
        z=np.where((self.core<r)&(r<self.shoulder),(r-self.core)/h,0.)
        outer=r>=self.shoulder
        delta=np.where(outer,r-self.F0,h*z**4*(2.5+z*(z-3.)))
        slope=np.sign(x)*np.where(outer,1.,z**3*(10.+z*(6.*z-15.)))
        curvature=30.*z*z*(1.-z)**2/h
        return delta,slope,curvature

    def clock(self,s):
        return self.at_contact+self.pair.gamma*np.asarray(s)

    def external(self,s):
        return self.clock(s)-self.pair.contact

    def central(self,s,xi=0.):
        return np.asarray(s)-self.pair.v*self.profile(xi)[0]

    def from_external(self,t):
        return (np.asarray(t)+self.pair.contact-self.at_contact)/self.pair.gamma

    def from_central(self,t,xi=0.):
        return np.asarray(t)+self.pair.v*self.profile(xi)[0]

    def owners(self,xyz):
        """Disjoint ownership. Absolute xi below the shoulder uses the tube."""
        xyz=np.asarray(xyz,dtype=float)
        z=xyz[...,2]
        return np.where(z>=self.shoulder,-1,np.where(z<=-self.shoulder,1,0))

    def _validate(self,xyz,host):
        if host not in (-1,0,1):
            raise ValueError('host must be -1, 0 or 1')
        if xyz.shape[-1:]!=(3,) or not np.isfinite(xyz).all():
            raise ValueError('need finite (...,3) disk coordinates')
        if np.any(np.hypot(xyz[...,0],xyz[...,1])>=self.pair.R):
            raise ValueError('disk chart cannot cover its own curved rim')
        if np.any(host*xyz[...,2]>32*np.finfo(float).eps*self.pair.a):
            raise ValueError('wrong exterior host for the signed disk coordinate')

    def event(self,s,xyz,host=0):
        """Return absolute chart event and d(chart)/d(s,x,y,xi) through order two.

        Within the shoulder the lab T of the event generally differs from
        clock(s). At the cut host=0 is canonical. An explicit host there
        asks for its one-sided limiting lab image.
        """
        xyz=np.asarray(xyz,dtype=float)
        self._validate(xyz,host)
        p=self.pair
        d,f,k=self.profile(xyz[...,2])
        t=self.throat.contact+np.asarray(s)-p.v*d
        if not np.isfinite(t).all():
            raise ValueError('nonfinite clock')
        e=np.empty(t.shape+(4,))
        e[...,0],e[...,1:]=t,xyz
        J=np.broadcast_to(np.eye(4),t.shape+(4,4)).copy()
        H=np.zeros(t.shape+(4,4,4))
        J[...,0,3]=-p.v*f
        H[...,0,3,3]=-p.v*k
        if host:
            L=p.boost(host)
            J=L@J
            H=np.einsum('ai,...ijk->...ajk',L,H)
            e=e@L.T
            e[...,1]+=host*p.b/2
            e[...,3]+=host*p.d/2
            # Preserve simultaneous time samples even at machine precision.
            outer=np.abs(xyz[...,2])>=self.shoulder
            e[...,0]=np.where(outer,self.clock(s),e[...,0])
            J[...,0,3]=np.where(outer,0.,J[...,0,3])
        return e,J,H

    def inverse(self,event,host=0):
        e=np.asarray(event,dtype=float)
        if e.shape[-1:]!=(4,) or not np.isfinite(e).all():
            raise ValueError('need finite absolute four-coordinates')
        if host:
            p=self.pair
            e=(e-np.array([0.,host*p.b/2,0.,host*p.d/2]))@p.boost(-host).T
        xyz=e[...,1:]
        self._validate(xyz,host)
        return self.from_central(e[...,0]-self.throat.contact,xyz[...,2]),xyz

    def labels(self,s,xyz,side):
        """Unique cold incident labels and orthonormal coframe on a shared slice."""
        e,J,_=self.event(s,xyz)
        lab,E,valid=geometry.frame(self.throat,self.central(s,e[...,3]),e[...,1:],side)
        return lab,E@J,valid

    def crossing(self,event,k,host):
        """Map a future tangent at an exact inward disk crossing to the other lab.

        No integration or affine-parameter rescaling is performed. Callers
        must locate the crossing first, for example by dense output.
        """
        if host not in (-1,1):
            raise ValueError('incoming lab host must be +/-1')
        s,xyz=self.inverse(event,host)
        if np.any(abs(xyz[...,2])>32*np.finfo(float).eps*self.pair.a):
            raise ValueError('ray event is not on the disk cut')
        k=np.asarray(k,dtype=float)
        L=self.pair.boost(-host)
        rest=k@L.T
        if not np.all((rest[...,0]>0.)&(host*rest[...,3]>0.)):
            raise ValueError('expected a future tangent crossing from the chosen bank')
        xyz=xyz.copy()
        xyz[...,2]=0.
        other=self.event(s,xyz,-host)[0]
        return other,rest@L.T

    def read(self,history,s,xyz,host=0,*,residual=False):
        """One donor at the requested physical event, in the common basis."""
        if history.pair!=(self.pair if host else self.throat):
            raise ValueError('source frame disagrees with donor pair')
        event,J,H=self.event(s,xyz,host)
        return pullback(*history.sample(event,residual=residual),J,H)


def _basis(u):
    """Endpoint values, slopes and derivatives for the unit Hermite interval."""
    q=1.-u
    return (q*q*(1.+2.*u),u*q*q,u*u*(1.+2.*q),-u*u*q),(
            -6.*u*q,q*(1.-3.*u),6.*u*q,u*(3.*u-2.))


def _axis(q,n):
    j=np.floor(q).astype(np.int64)
    if n<6 or np.any((q<2.)|(q>n-3.)):
        raise ValueError('requested jet lies outside the donor interpolation halo')
    j=np.minimum(j,n-4)
    # Fourth-order node slopes are shared by both adjacent Hermite cells.
    A=np.array([[0,0,12,0,0,0],[1,-8,0,8,-1,0],
                [0,0,0,12,0,0],[0,1,-8,0,8,-1]],float)/12.
    W,D=_basis(q-j)
    return j[:,None]+np.arange(-2,4),np.stack(W,axis=1)@A,np.stack(D,axis=1)@A


def _space(arr,xyz,origin,h):
    """C1 tensor-product interpolation and its analytic first derivative."""
    result=np.empty((len(xyz),4,4,4))
    for first in range(0,len(xyz),384):
        segment=slice(first,first+384)
        q=(xyz[segment]-origin)/h
        (i,x,dx),(j,y,dy),(k,z,dz)=[_axis(a,n) for a,n in zip(q.T,arr.shape)]
        samples=arr[i[:,:,None,None],j[:,None,:,None],k[:,None,None,:]]
        for d,a,b,c in ((0,x,y,z),(1,dx/h,y,z),(2,x,dy/h,z),(3,x,y,dz/h)):
            result[segment,d]=np.einsum('ni,nj,nk,nijkab->nab',a,b,c,samples,optimize=True)
    return result


class History:
    """Two consecutive Collision states. No time extrapolation or frame mixing.

    Interpolate only the evolved remainder. Reconstruct both moving cold
    contributions analytically at the query. Events are absolute ct in m.
    """
    def __init__(self,collision):
        self.pair=collision.pair
        self.origin=collision.origin.copy()
        self.dx=collision.mesh.dx
        self.shape=collision.state[0].shape
        self.frames=[]
        self.capture(collision)

    def capture(self,c):
        if (c.pair!=self.pair or not np.array_equal(c.origin,self.origin)
                or c.mesh.dx!=self.dx or c.state[0].shape!=self.shape):
            raise ValueError('new donor grid requires a fresh history')
        t=float(c.t)+self.pair.contact
        if not np.isfinite(t) or self.frames and t<=self.frames[-1][0]:
            raise ValueError('donor times must increase')
        self.frames=self.frames[-1:]+[(t,c.state[0].copy(),c.state[1].copy())]
        return self

    def sample(self,events,*,residual=False):
        e=np.asarray(events,dtype=float)
        if e.shape[-1:]!=(4,) or not np.isfinite(e).all():
            raise ValueError('need finite donor events (...,4)')
        a=e.reshape(-1,4)
        t,xyz=a[:,0],a[:,1:]
        left,right=self.frames[0][0],self.frames[-1][0]
        tol=16.*np.finfo(float).eps*max(1.,abs(left),abs(right))
        if np.any((t<left-tol)|(t>right+tol)):
            raise ValueError('donor time extrapolation forbidden')
        def space(field):
            return _space(field,xyz,self.origin,self.dx)
        if len(self.frames)==1:
            data=space(self.frames[0][1])
            dt=space(self.frames[0][2])[:,0]
        else:
            h=right-left
            u=np.where(t<left,0.,np.where(t>right,1.,(t-left)/h))
            W,D=_basis(u)
            data=np.zeros((len(t),4,4,4))
            dt=np.zeros((len(t),4,4))
            for i in range(4):
                scale=h if i%2 else 1.
                f=space(self.frames[i//2][1+i%2])
                data+=f*(scale*W[i])[:,None,None,None]
                dt+=f[:,0]*(scale/h*D[i])[:,None,None]
        g=data[:,0].copy()
        dg=data
        dg[:,0]=dt
        if not residual:
            g+=geometry.ETA
            for side in (-1,1):
                ref,der,_=geometry.cold(self.pair,t-self.pair.contact,xyz,side)
                g+=ref-geometry.ETA
                dg+=der
        return g.reshape(e.shape[:-1]+(4,4)),dg.reshape(e.shape[:-1]+(4,4,4))
