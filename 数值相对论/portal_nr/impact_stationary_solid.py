"""An uncut periodic two-phase rim on a stationary atlas.

X is absolute, in the collar lattice coordinates (x,h*theta,dx*nz*phi/2pi).
The last coordinate lives on the lift of the circle. Only field sampling
wraps it. There is a single massive degree of freedom at each boundary
node including both ends of each meridian. No duplicated corner, ghost
particle, artificial cross-section or massless cap trace is required.

Stress and cold are integrated densitized contravariant sources 2*dV*dg/h².
Divide by the Eulerian cell volume when scattering. Canonical impulses
and energy reports include the phase sign, before the common 1/h².
"""
from copy import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import math
import os
from types import SimpleNamespace
from typing import NamedTuple
import numpy as np
from numba import njit,get_num_threads

if __package__:
    from . import impact_bridge_grid as bg,impact_bridge_slicing as sl
    from . import impact_material as mat,impact_ring_heat as ring_heat
    from . import impact_stationary_matter as local
else:
    import impact_bridge_grid as bg,impact_bridge_slicing as sl
    import impact_material as mat,impact_ring_heat as ring_heat
    import impact_stationary_matter as local


def clock(*,core=.024,shoulder=.118,inner=.48,outer=1.47,ramp=.3):
    """A single s=0 material slice with room for the axial transport flow."""
    return sl.Slicing(sl.at.Atlas(core=core,shoulder=shoulder),inner,outer,ramp,True)


class State(NamedTuple):
    X:np.ndarray
    P:np.ndarray
    heat:np.ndarray


@dataclass
class Stage:
    g:np.ndarray
    Q:np.ndarray
    velocity:np.ndarray
    force:np.ndarray
    H:np.ndarray
    action:mat.State
    rate:float
    report:dict
    _weight:np.ndarray

    @property
    def stress(self):
        return self._weight[...,None,None]*self.action.dg


def _axis(a,n,grading):
    """Endpoint-clustered coordinates and trapezoidal widths."""
    if not (type(n) is int and n>=5 and 0.<=grading<=1.):
        raise ValueError('need at least five material nodes and grading in [0,1]')
    s=np.linspace(-1.,1.,n)
    x=a*((1.-grading)*s+grading*np.sin(.5*np.pi*s))
    x=.5*(x-x[::-1])
    h=np.diff(x)
    if not np.all(h>0.):raise ValueError('unresolvable material cells')
    weight=.5*np.r_[h[0],h[1:]+h[:-1],h[-1]]
    pitch=np.r_[h[0],np.minimum(h[1:],h[:-1]),h[-1]]
    # The two open axes have physical faces at both ends. The endpoint
    # rows couple the even and odd sublattices of this SBP2 derivative.
    # The periodic azimuth retains Ring's paired operator instead.
    D=np.zeros((n,n))
    i=np.arange(1,n-1)
    D[i,i+1],D[i,i-1]=.5,-.5
    D[0,:2]=D[-1,-2:]=[-.5,.5]
    D/=weight[:,None]
    return x,weight,pitch,D


def _lump(u,rim):
    """Integrate the label volume and common mass on the same linear hats.

    At a corner C=Z=0. A point sample assigns essentially no inertia
    there. Pull each corner square back to two triangles with a Duffy
    map to integrate the directional limit of the mass law. The four
    corners are identical under reflection of the two material axes.
    """
    q,r=np.polynomial.legendre.leggauss(24)
    q,r=.5*(1.+q),.5*r
    d=np.diff(u)
    z=np.cos((u[:-1,None]+d[:,None]*q).ravel()/rim.h)
    h=len(q)
    H=np.zeros((len(u),len(z)))
    for i,dx in enumerate(d):
        H[i:i+2,i*h:(i+1)*h]=dx*r*np.array([1.-q,q])
    V=np.zeros((len(u),len(u)))
    M=np.zeros_like(V)
    Z=z[None,:]
    for i in range(0,len(d),8):
        end=min(i+8,len(d))
        rows=slice(i,end+1)
        cols=slice(i*h,end*h)
        C=z[cols,None]
        B=np.pi/2.-C
        J=B*(1.+B*Z/rim.D)
        w=bg.mesh.constitutive_weight(C,Z)
        if i==0:w[:h,:h]=w[:h,-h:]=0.
        if end==len(d):w[-h:,:h]=w[-h:,-h:]=0.
        V[rows]+=H[rows,cols]@J@H.T
        M[rows]+=H[rows,cols]@(J*w)@H.T
    x,y=np.meshgrid(q,q)
    jac=d[0]**2*x*np.outer(r,r)
    corner=np.zeros((2,2))
    for a,b in ((x,x*y),(x*y,x)):
        C,Z=np.sin(a*d[0]/rim.h),np.sin(b*d[0]/rim.h)
        B=np.pi/2.-C
        J=B*(1.+B*Z/rim.D)
        w=bg.mesh.constitutive_weight(C,Z)
        corner+=np.einsum('xy,ixy,jxy->ij',jac*J*w,[1.-a,a],[1.-b,b])
    sides=(slice(0,2),slice(-1,-3,-1))
    for i in sides:
        for j in sides:M[i,j]+=corner
    for A in (V,M):
        A[:]=.5*(A+A[::-1])
        A[:]=.5*(A+A[:,::-1])
    return V,M/V


def _sum(x):
    return x.sum(axis=(1,2,3))


@njit(inline='always')
def _triple(a,b,c):
    return (a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])
            +a[2]*(b[0]*c[1]-b[1]*c[0]))


@njit(inline='always')
def _bisect(work,i,stride):
    # The five controls of two adjacent quadratic Bernstein segments,
    # sharing the true midpoint. Apply to every ballistic power together.
    for k in range(4):
        b=work[i+2*stride,k]
        left=.5*(work[i,k]+b)
        right=.5*(b+work[i+4*stride,k])
        work[i+stride,k]=left
        work[i+2*stride,k]=.5*(left+right)
        work[i+3*stride,k]=right


@njit(inline='always')
def _ballistic_rate(p):
    # If sum(c_k)*dt<1, sum((c_k*dt)^k)<1, where c_k=(-p_k/p_0)^(1/k)
    # for negative terms. Positive terms do not threaten orientation.
    d=p[0]
    q=-p[1]/d if p[1]<0. else 0.
    if p[2]<0.:q+=math.sqrt(-p[2]/d)
    if p[3]<0.:q+=(-p[3]/d)**(1./3.)
    return q


@njit(cache=not __package__)
def _resolve(p):
    """Resolve an ambiguous subcell by exact de Casteljau restriction.

    If the gap between the lower and upper bounds on the minimum is
    larger than the positive margin itself, a small control may be a
    poor estimate of compression. Bisect only along the direction of
    greatest curvature at the limiting control. No trajectories or
    material forces are recomputed.
    """
    pending=[p]
    lower=math.inf
    rate=0.
    while pending:
        block=pending.pop()
        sample=math.inf
        for j in (0,2,6,8,18,20,24,26):
            if not block[j,0]>0.:raise ArithmeticError('folded trilinear material cell')
            sample=min(sample,block[j,0])
        m=np.argmin(block[:,0])
        bound=block[m,0]
        if sample-bound<=bound:
            lower=min(lower,bound)
            for j in range(27):rate=max(rate,_ballistic_rate(block[j]))
            continue
        stride=0
        curve=-math.inf
        for s in (1,3,9):
            if (m//s)%3==1:
                c=block[m-s,0]+block[m+s,0]-2.*bound
                if c>curve:stride,curve=s,c
        if stride==0:raise ArithmeticError('invalid trilinear control')
        a,b=block.copy(),block.copy()
        for j in range(27):
            if (j//stride)%3!=1:continue
            for k in range(4):
                u=.5*(block[j-stride,k]+block[j,k])
                v=.5*(block[j,k]+block[j+stride,k])
                a[j,k],b[j,k]=u,v
                a[j+stride,k]=b[j-stride,k]=.5*(u+v)
        pending.append(a)
        pending.append(b)
    return lower,rate


@njit(cache=not __package__)
def _certificate(p,work):
    """Bound the unchanged polynomial on the eight half-size boxes."""
    for i in range(3):
        for j in range(3):
            for k in range(3):
                for t in range(4):
                    work[50*i+10*j+2*k,t]=p[9*i+3*j+k,t]
    for i in (0,2,4):
        for j in (0,2,4):_bisect(work,5*i+j,25)
    for i in range(5):
        for j in (0,2,4):_bisect(work,25*i+j,5)
    for i in range(0,125,5):_bisect(work,i,1)
    lower=np.min(work[:,0])
    sample=math.inf
    for i in (0,2,4):
        for j in (0,2,4):
            for k in (0,2,4):sample=min(sample,work[25*i+5*j+k,0])
    if not sample>0.:raise ArithmeticError('folded trilinear material cell')
    if sample-lower>lower:return _resolve(p)
    rate=0.
    for j in range(125):rate=max(rate,_ballistic_rate(work[j]))
    return lower,rate


@njit(cache=not __package__,nogil=True)
def _cells(D,v,nodes,dx,lo=0,hi=-1):
    """Bound det(dX/dlabel) of every moving trilinear hexahedron.

    A derivative column interpolates four parallel edges. Their triple
    product gives the 27 tensor Bernstein coefficients of the Jacobian,
    each a cubic in ballistic time. Positive coefficients certify the
    entire cell, including its interior and the azimuthal seam.
    """
    phases,n,_,nz,_=D.shape
    E=np.empty((3,4,3))
    V=np.empty_like(E)
    p=np.empty((27,4))
    work=np.empty((125,4))
    lower=corner=math.inf
    rate=0.
    for m in range(phases):
        for i in range(lo,n-1 if hi<0 else hi):
            h=nodes[i+1]-nodes[i]
            for j in range(n-1):
                w=nodes[j+1]-nodes[j]
                for k in range(nz):
                    l=(k+1)%nz
                    for q in range(4):
                        a,b=q//2,q%2
                        z=k if b==0 else l
                        for t in range(3):
                            E[0,q,t]=(D[m,i+1,j+a,z,t]-D[m,i,j+a,z,t])/h+(t==0)
                            E[1,q,t]=(D[m,i+a,j+1,z,t]-D[m,i+a,j,z,t])/w+(t==1)
                            E[2,q,t]=(D[m,i+a,j+b,l,t]-D[m,i+a,j+b,k,t])/dx+(t==2)
                            V[0,q,t]=(v[m,i+1,j+a,z,t]-v[m,i,j+a,z,t])/h
                            V[1,q,t]=(v[m,i+a,j+1,z,t]-v[m,i+a,j,z,t])/w
                            V[2,q,t]=(v[m,i+a,j+b,l,t]-v[m,i+a,j+b,k,t])/dx
                    p[:]=0.
                    for a in range(4):
                        x,u=E[0,a],V[0,a]
                        for b in range(4):
                            y,r=E[1,b],V[1,b]
                            for c in range(4):
                                z,s=E[2,c],V[2,c]
                                I,J,K=b//2+c//2,a//2+c%2,a%2+b%2
                                f=1./((1+(I==1))*(1+(J==1))*(1+(K==1)))
                                ix=9*I+3*J+K
                                d=_triple(x,y,z)
                                if f==1.:corner=min(corner,d)
                                p[ix,0]+=f*d
                                p[ix,1]+=f*(_triple(u,y,z)+_triple(x,r,z)+_triple(x,y,s))
                                p[ix,2]+=f*(_triple(u,r,z)+_triple(u,y,s)+_triple(x,r,s))
                                p[ix,3]+=f*_triple(u,r,s)
                    bound,q=_certificate(p,work)
                    lower=min(lower,bound)
                    rate=max(rate,q)
    return lower,corner,rate


_cell_pool=ThreadPoolExecutor(max_workers=min(8,get_num_threads()),thread_name_prefix='cell')


def _cell_bounds(D,v,nodes,dx):
    # Independent x slabs share only a read-only row of vertices. The
    # nonlinear Bernstein subdivision may raise on a true interior fold.
    # Read every result through Future.result to propagate that failure.
    n=D.shape[1]
    if D[...,0].size<8192 or os.getenv('PORTAL_NR_V17_BACKEND')=='reference':
        return _cells(D,v,nodes,dx)
    jobs=[_cell_pool.submit(_cells,D,v,nodes,dx,i,i+1) for i in range(n-1)]
    lo,corner,rate=zip(*(job.result() for job in jobs))
    return min(lo),min(corner),max(rate)


class Solid:
    """All material labels, independent of the resolution of the field."""

    def __init__(self,grid,frame,*,n=None,grading=0.,surface=None):
        if grid.nz%6 or grid.nz<6:
            raise ValueError('azimuth must include both exterior contact angles')
        if grid.s!=0. or frame.s0!=0. or frame.grid is not grid:
            raise ValueError('need a common s=0 anchor')
        self.grid,self.frame=grid,frame
        self.rim=grid.rim
        self.pair=grid.rim.pair
        self.n=n=grid.n+1 if n is None else n
        self.nz=grid.nz
        self.dx=grid.dx
        self.length=self.nz*self.dx
        self.basis=grid.basis
        self.scale=self.basis.diagonal()[1:].copy()
        self.grading=grading
        u,w,h,self.D=_axis(self.pair.a,n,grading)
        self.nodes,self.widths=u,w
        self.xyz=np.stack(np.meshgrid(u,u,self.dx*np.arange(self.nz),indexing='ij'),axis=-1)
        shape=self.xyz.shape[:-1]
        self.pitch=np.empty((n,n,1,3))
        self.pitch[...,0],self.pitch[...,1],self.pitch[...,2]=h[:,None,None],h[None,:,None],self.dx
        x,y=self.xyz[...,0]/self.rim.h,self.xyz[...,1]/self.rim.h
        C,Z=np.cos(x),np.cos(y)
        B=np.pi/2-C
        F=self.scale[2]*(1.+B*Z/self.rim.D)
        measure,mass=_lump(u,self.rim)
        self.vol=np.broadcast_to((measure*self.scale[2]*self.dx)[...,None],shape)
        self.Q0=np.zeros(shape+(3,3))
        self.Q0[...,0,0],self.Q0[...,1,1],self.Q0[...,2,2]=1.,1./B,1./F
        j,t=C/B,C*Z/(self.rim.D+B*Z)
        self.coeff=self.c=.5*np.stack((-(j+t),j*(t-1.),t*(j-1.)),axis=-1)
        self.w=np.broadcast_to(mass[...,None],shape)
        self.sign=self.sgn=np.array([1.,-1.])[:,None,None,None]
        if not np.all(3.*self.w[...,None]>abs(self.coeff)):
            raise ValueError('unresolved signed mass coefficients')
        # The original collar labels were stationary. The absolute
        # momentum survives this spatially identical change of clock.
        old,dg=frame.reference(0,self.xyz)
        zero=np.zeros((2,)+self.xyz.shape)
        self.ref=mat.evaluate(old,self.Q0,zero,self.w,self.coeff,self.sign)
        self.p0=self.ref.p
        self.body0=local.old_balance(self.ref,self.Q0,old,dg)
        self.force0=self.elastic(self.ref.dQ)+self.body0
        self.g0=frame.spatial(0,self.xyz)[0]
        self.bias=self._drift(self.xyz)
        ref=mat.evaluate(self.g0,self.Q0,self.bias,self.w,self.coeff,self.sign)
        self.handoff_error=float(np.max(abs(ref.p-self.p0)))
        X=np.broadcast_to(self.xyz,zero.shape).copy()
        self.state0=State(X,self.p0.copy(),np.zeros(X.shape[:-1]))
        self.heat=self.state0.heat
        # Use the live Legendre arithmetic for the source baseline and
        # wave detector. Never add this roundoff term to a trajectory.
        initial,ref=mat.canonical(self.g0,self.Q0,self.p0,self.w,self.coeff,self.sign,
                                  heat=self.state0.heat)
        self.vround=initial-self.bias
        self.weight=2.*self.vol/self.rim.h**2
        self.cold=self.weight[...,None,None]*ref.dg
        if surface is None:
            if __package__:from .impact_stationary_surface_map import Surface
            else:from impact_stationary_surface_map import Surface
            surface=Surface(frame)
        self.surface=surface

    def _drift(self,x):
        points=x.reshape(-1,3)
        # The CUDA sampler already evaluated this transport column at
        # the end of the drift. Only reuse it for the identical sites.
        saved=getattr(self,'_last_transport',None)
        if saved is not None:
            self._last_transport=None
            frame,blocks,velocity=saved
            if (frame is self.frame and len(blocks)==len(velocity)
                    and sum(len(z) for z in velocity)==len(points)
                    and all(np.array_equal(p.view(np.uint64),points[8192*i:8192*i+len(p)].view(np.uint64))
                            for i,(p,_,_) in enumerate(blocks))):
                return np.concatenate(velocity).reshape(x.shape)
        out=np.empty_like(points)
        for i in range(0,len(points),8192):
            r=slice(i,i+8192)
            out[r]=-self.frame.jet(0,points[r])[0][...,1:,0]
        return out.reshape(x.shape)

    def positions(self,X):
        """Wrap only the copy used by the periodic metric sampler."""
        p=X.copy()
        p[...,2]%=self.length
        return p

    def gradient(self,D):
        """Gradient of displacements, never a difference across a branch cut."""
        return np.stack((bg.mesh.along(self.D,D,1),bg.mesh.along(self.D,D,2),
                         bg._angular(D)/self.dx),axis=-1)@self.Q0

    def deformation(self,X):
        D=X-self.xyz
        D-=D[:,:1,:1,:1].copy()
        Q=self.Q0+self.gradient(D)
        inv,det=mat._inverse(Q)
        if not np.all(det>0.):raise ArithmeticError('folded periodic material')
        return Q,inv,float(det.min())

    def elastic(self,derivative):
        f=(derivative@self.Q0.swapaxes(-1,-2))*self.vol[...,None,None]
        div=(bg.mesh.along(self.D.T,f[...,0],1)+bg.mesh.along(self.D.T,f[...,1],2)
             +bg._angular(f[...,2],True)/self.dx)
        return div/self.vol[...,None]

    def _rate(self,g,v,inv):
        gamma,gi,beta,a2,_=mat._metric(g)
        A=(self.Q0@inv)/self.pitch[...,None]
        z=v+beta
        v2=mat._dot(z,mat._mv(gamma,z))/a2
        if not np.all(v2<1.):raise ArithmeticError('noncausal periodic material')
        r=abs(mat._mv(A,z)).sum(-1)+np.sqrt(a2*abs(A@gi@A.swapaxes(-1,-2)).sum((-2,-1)))
        return float(r.max()),float((a2*(1.-v2)).min()),float(np.sqrt(v2.max()))

    def cell_rates(self,X,v):
        """Return cell geometry and a kinematic limit for the next drift."""
        lower,corner,rate=_cell_bounds(X-self.xyz,v,self.nodes,self.dx)
        return dict(cell_volume_lower=lower,cell_corner_ratio=corner,cell_rate=rate,
                    cell_certified=lower>0.)

    def _energy(self,state,H):
        return _sum(self.vol*(H+mat._dot(self.force0,state[0]-self.xyz)))

    def evaluate(self,state,sample,t=0.):
        """sample(t,points) gives g, dg at N wrapped points, derivative first."""
        X,P,e=state
        Q,inv,det=self.deformation(X)
        points=self.positions(X).reshape(-1,3)
        G=np.empty((len(points),4,4))
        J=None
        for i in range(0,len(points),8192):
            k=slice(i,i+8192)
            g,d=local._sample(sample,t,points[k])
            G[k]=g
            if J is None:J=np.empty((len(points),)+d.shape[1:])
            J[k]=d
        G=G.reshape(X.shape[:-1]+(4,4))
        J=J.reshape(X.shape[:-1]+J.shape[1:])
        v,a=mat.canonical(G,Q,P,self.w,self.coeff,self.sign,heat=e)
        H=mat._dot(v,P)-a.L
        # Subtract the known static residual using the exact transpose.
        # The new spatial derivative retains all derivatives of chart drift.
        f=self.elastic(a.dQ-self.ref.dQ)
        f+=np.einsum('...ij,...kij->...k',a.dg,J[...,-3:,:,:])-self.body0
        if not np.isfinite(f).all():raise ArithmeticError('invalid material force')
        rate,clock,speed=self._rate(G,v,inv)
        cells=self.cell_rates(X,v)
        rate=max(rate,cells['cell_rate'])
        power=None
        if J.shape[-3]==4:
            power=-_sum(self.vol*np.einsum('...ij,...ij->...',a.dg,J[...,0,:,:]))
        info=dict(t=float(t),rate=rate,min_clock=clock,min_det=det,max_speed=speed,**cells,
                  energy=self._energy(state,H).tolist(),heat=_sum(self.vol*e).tolist(),
                  metric_power=None if power is None else power.tolist())
        return Stage(G,Q,v,f,H,a,rate,info,self.weight)

    def wave(self,state,g,Q,dt,rate=.25,*,length=None,transfer=None,flux=None,work=None,mass=None):
        """Heat the entire closed rim using the periodic, signed wave kernel."""
        X,P,e=state
        x=self.positions(X)
        model=copy(self)
        model.p0=np.zeros_like(P)
        model.heat=e.copy()
        momentum=P.copy()
        grid=SimpleNamespace(ring=model,state=(None,None,X-self.xyz,momentum),basis=self.basis)
        bias=self._drift(x)+self.vround if dt*rate else None
        info=ring_heat.wave(grid,self.vol,dt,rate,sampled=(model,x,Q,None,g),mass=mass,
                            length=length,bias=bias,transfer=transfer,flux=flux,work=work)
        return State(X,momentum,model.heat),info

    def advance(self,state,sample,t,dt,*,memory=None,heat_rate=.25,heat_length=.0004,
                initial=None,deposit=None,transfer=None,flux=None,work=None):
        """Swept half drifts, midpoint absolute force and one thermalization.

        Return (state,(first,second),memory,report). Event offsets in each
        half are local. Pass memory through both steps and checkpoints.
        deposit(time,midstate,stage) receives the smooth midpoint stress.
        """
        if __package__:from . import impact_stationary_envelope as contact
        else:import impact_stationary_envelope as contact
        h=.5*dt
        if not (t<t+h<t+dt<math.inf and 0.<=heat_rate<math.inf and
                (heat_length is None or 0.<heat_length<math.inf)):
            raise ValueError('invalid step or wave parameters')
        stage=self.evaluate(state,sample,t) if initial is None else initial
        if stage.report['t']!=t:raise ValueError('stale stationary stage')
        start=stage.report
        left,L,memory=contact.drift(self,h,state,stage.g,stage.Q,stage.velocity,
                                    self.surface,memory=memory)
        X,P,e=left
        mid=State(X,P+h*stage.force,e)
        del stage,initial
        stage=self.evaluate(mid,sample,t+h)
        middle=stage.report
        if deposit is not None:deposit(t+h,mid,stage)
        before=State(X,P+dt*stage.force,e)
        # Inertia at a predicted endpoint, but start the second sweep at
        # the actual midpoint. The first half's impulses occur only once.
        pred=X+h*stage.velocity
        del stage,mid,left
        Q=self.deformation(pred)[0]
        g=local._values(sample,t+dt,self.positions(pred))
        v=mat.velocity(g,Q,before.P,self.w,self.coeff,self.sign,heat=e)
        end,R,memory=contact.drift(self,h,before,g,Q,v,self.surface,memory=memory)
        del Q,g,v,pred,before
        Q,inv,det=self.deformation(end[0])
        g=local._values(sample,t+dt,self.positions(end[0]))
        new,waves=self.wave(end,g,Q,dt,heat_rate,length=heat_length,transfer=transfer,
                            flux=flux,work=work)
        v,a=mat.canonical(g,Q,new.P,self.w,self.coeff,self.sign,heat=new.heat)
        rate,clock,speed=self._rate(g,v,inv)
        cells=self.cell_rates(new.X,v)
        for key in ('cell_volume_lower','cell_corner_ratio'):
            cells[key]=min(cells[key],start[key],middle[key])
        cells['cell_rate']=max(cells['cell_rate'],start['cell_rate'],middle['cell_rate'])
        cells['cell_certified']=cells['cell_volume_lower']>0.
        energy=self._energy(new,mat._dot(v,new.P)-a.L)
        power=middle['metric_power']
        rate=max(start['rate'],middle['rate'],rate,cells['cell_rate'])
        out=dict(t=float(t+dt),dt=float(dt),rate=rate,cfl=float(rate*dt),**cells,
                 min_clock=min(clock,start['min_clock'],middle['min_clock']),
                 min_det=min(det,start['min_det'],middle['min_det']),
                 max_speed=max(speed,start['max_speed'],middle['max_speed']),
                 energy=energy.tolist(),heat=_sum(self.vol*new.heat).tolist(),waves=waves,
                 metric_work=None if power is None else (dt*np.asarray(power)).tolist(),
                 energy_defect=None if power is None else
                     (energy-start['energy']-dt*np.asarray(power)).tolist(),
                 events=[len(r['events']) for r in L+R],gap=min(r['gap'] for r in L+R),
                 unresolved_depth=max(r['unresolved_depth'] for r in L+R),
                 error=max(r['error'] for r in L+R),
                 impulse=[a['impulse']+b['impulse'] for a,b in zip(L,R)])
        return new,(L,R),memory,out
