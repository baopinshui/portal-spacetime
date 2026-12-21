"""Product atlas on the spatial manifold of a synchronized Cauchy slice.

Coordinates are labels transported by a single compatible initial flow.
All reference data and transition functions are functions of those labels.
The Einstein and material equations evolve in s. Never evaluate a future
ballistic reference trajectory, including for interpolation or radiation.
"""
from copy import copy
from numba import njit,prange
import numpy as np

if __package__:
    from .impact_stationary_tensor import gather_frames
    from . import impact_stationary_radiation as radiation
    from . import impact_bridge_coupled as cs, impact_bridge_feedback as fb
    from . import impact_bridge_exterior_exchange as ex, impact_topology as topology
    from . import impact_projection as proj, impact_material as mat
else:
    from impact_stationary_tensor import gather_frames
    import impact_stationary_radiation as radiation
    import impact_bridge_coupled as cs, impact_bridge_feedback as fb
    import impact_bridge_exterior_exchange as ex, impact_topology as topology
    import impact_projection as proj, impact_material as mat

bg,at=cs.bg,cs.bg.at
peak=cs.vol._peak


def product(J):
    """Lift a spatial transition to R x Sigma with the identity time map."""
    B=J.copy()
    B[...,0,:]=B[...,:,0]=0.
    B[...,0,0]=1.
    return B


@njit(cache=not __package__,parallel=True)
def _blend(U,V,idx,weights):
    # Positive stencils often have much less support than their rectangular
    # storage. The frozen graph has no derivative of any interpolation weight.
    a=np.zeros((len(idx),4,4))
    b=np.zeros_like(a)
    for i in prange(len(a)):
        for k in range(idx.shape[1]):
            w=weights[i,k]
            if w==0.:continue
            j=idx[i,k]
            for m in range(4):
                for n in range(4):
                    a[i,m,n]+=w*U[j,m,n]
                    b[i,m,n]+=w*V[j,m,n]
    return a,b


@njit(cache=not __package__,parallel=True)
def _single(U,idx,weights):
    a=np.zeros((len(idx),4,4))
    for i in prange(len(a)):
        for k in range(idx.shape[1]):
            w=weights[i,k]
            if w==0.:continue
            j=idx[i,k]
            for m in range(4):
                for n in range(4):
                    a[i,m,n]+=w*U[j,m,n]
    return a


class FixedTransfer(ex.Transfer):
    def single(self,arrays):
        return at.tensor(_single(arrays[self.src].reshape(-1,4,4),self.idx,self.w),self.J)

    def read(self,pairs):
        u,v=pairs[self.src]
        a,b=_blend(u.reshape(-1,4,4),v.reshape(-1,4,4),self.idx,self.w)
        return at.tensor(a,self.J),at.tensor(b,self.J)


class FixedCorner:
    def compact(self,op):
        # The moving atlas also needs readers for time derivatives and
        # rejected stencils. On the frozen graph only nonzero weights
        # contribute. Keep the reader order for the transpose sum.
        used=np.zeros(op.size,bool)
        used[op.lookup[op.w!=0.]]=True
        used[-1]=True  # padding for unavailable donors stays zero
        self.size=int(used.sum())
        key=np.full(op.size,self.size-1,dtype=op.lookup.dtype)
        key[used]=np.arange(self.size)
        self.lookup=key[op.lookup]
        self.readers=[]
        for k,j,i,B in op.readers:
            keep=used[j]
            if keep.any():
                self.readers.append((k,key[j[keep]],i[keep],product(B[keep])))
        if hasattr(op,'host'):self.host=op.host[used]

    def single(self,arrays):
        x=np.zeros((self.size,4,4))
        for k,j,i,B in self.readers:
            gather_frames(arrays[k].reshape(-1,4,4),i,B,j,x)
        return at.tensor(_single(x,self.lookup,self.w),self.J)

    def read(self,pairs):
        x=np.zeros((self.size,4,4))
        v=np.zeros_like(x)
        for k,j,i,B in self.readers:
            for src,out in zip(pairs[k],(x,v)):
                gather_frames(src.reshape(-1,4,4),i,B,j,out)
        a,b=_blend(x,v,self.lookup,self.w)
        return at.tensor(a,self.J),at.tensor(b,self.J)


def static_ops(ops):
    result=[]
    for op in ops:
        cls=FixedTransfer if hasattr(op,'src') else FixedCorner
        a=cls.__new__(cls)
        a.__dict__.update(vars(op))
        if len(a.dst):
            a.J=product(op.J)
            if hasattr(op,'src'):
                a.advect=np.zeros_like(op.advect)
                a.D=None
            else:
                a.dJ=None
                a.dw=np.zeros_like(op.dw)
                a.compact(op)
        result.append(a)
    return result


def freeze(graph):
    """Retain only spatial transition data. Never mutate the incoming graph."""
    a=copy(graph)
    a.edges=[static_ops(ops) for ops in graph.edges]
    a.inset=static_ops(graph.inset)
    a.deep=graph.deep.copy()
    a.product=True
    return a


def align(graph,fields):
    """Match receiver and interpolated donor spatial frames at s0.

    Congruence on the *tensor interpolation*, not a coordinate change.
    For a nonnegative stencil the live spatial metric is now a sum
    of positive matrices, even in a rapidly distorting overlap. The
    transpose deposition uses exactly the same (constant) matrix.
    """
    refs=[(f.G,f.G) for f in fields]
    err=0.
    for f,mask,ops in zip(fields,graph.targets,graph.edges):
        metric=f.G[mask,1:,1:]
        for op in ops:
            if not len(op.dst):continue
            a=op.read(refs)[0][:,1:,1:]
            b=metric[op.dst]
            R=np.linalg.solve(np.linalg.cholesky(a).swapaxes(1,2),
                              np.linalg.cholesky(b).swapaxes(1,2))
            op.J[:,1:,1:]=op.J[:,1:,1:]@R
            err=max(err,peak(R.swapaxes(1,2)@a@R-b))
    return err


def _grad(u,h,periodic,active):
    # At ray-supporting vertices use the *same* shared endpoint
    # polynomial as the incoming archive, including its one-sided slopes.
    # The remaining GH-only stencil points have a filled halo instead.
    if not u.any():return np.broadcast_to(0.,u.shape[:3]+(3,4,4))
    d=np.stack(np.gradient(u,h,axis=(0,1,2),edge_order=2),axis=3)
    for axis in range(3):
        ok=np.roll(active,1,axis)|np.roll(active,-1,axis)
        if not periodic or axis!=2:
            edge=ok.swapaxes(0,axis)
            a=active.swapaxes(0,axis)
            edge[0],edge[-1]=a[1],a[-2]
        sel=np.flatnonzero(active&ok)
        for j in range(0,len(sel),8192):
            ids=sel[j:j+8192]
            loc,w=fb._slopes(active,ids,axis,periodic)
            d.reshape(-1,3,4,4)[ids,axis]=np.einsum('ik,ikab->iab',w,u.reshape(-1,4,4)[loc])/h
    return d


def _covariant(g,dense):
    return (g@dense@g)/np.sqrt(-np.linalg.det(g))[...,None,None]


def jump(G,S):
    """Response of g_ss to a densitized contravariant source or its time integral."""
    ix=np.nonzero(np.any(S!=0.,axis=(-1,-2)))
    g=G[ix]
    a=S[ix]
    trace=np.einsum('...ij,...ji->...',g,a)
    norm=np.linalg.inv(g)[...,0,0]*np.sqrt(-np.linalg.det(g))
    return ix,(trace[...,None,None]*g-2.*g@a@g)/norm[...,None,None]


def speed(G):
    a,gi,beta,lapse,_=mat._metric(G)
    return float(np.max(abs(beta).sum(-1)+np.sqrt(lapse*abs(gi).sum((-2,-1)))))


@njit(cache=not __package__)
def _lap(v,a,active,periodic,L):
    """Cell face diffusion, centered differences on the synchronized slice."""
    nx,ny,nz=active.shape
    for i in range(1,nx-1):
        for j in range(1,ny-1):
            for k in range(0 if periodic else 1,nz if periodic else nz-1):
                if not active[i,j,k]:continue
                lo,hi=(k-1)%nz,(k+1)%nz
                for m in range(4):
                    for n in range(m,4):
                        z=2.*v[i,j,k,m,n]
                        t=((v[i-1,j,k,m,n]+v[i+1,j,k,m,n]-z)
                           +(v[i,j-1,k,m,n]+v[i,j+1,k,m,n]-z)
                           +(v[i,j,lo,m,n]+v[i,j,hi,m,n]-z))
                        a[i,j,k,m,n]+=L*t
                        a[i,j,k,n,m]=a[i,j,k,m,n]


class StrainLaplacian:
    """Apply the same scalar stencil to reference-frame perturbations.

    G0_ij = L L^T on the fixed spatial slice. A spatially constant
    fractional strain, e.g. U_ij = eps G0_ij, now has zero dissipation.
    No live metric eigenvalues or derivatives enter the stencil.
    """
    def __init__(self,reference):
        self.L=np.linalg.cholesky(reference[...,1:,1:])
        self.inv=np.linalg.inv(self.L)

    @staticmethod
    def transform(x,L):
        y=x.copy()
        y[...,1:,:]=L@y[...,1:,:]
        y[...,:,1:]=y[...,:,1:]@L.swapaxes(-1,-2)
        return y

    def __call__(self,x,a,active,periodic,L):
        y=np.zeros_like(x)
        _lap(self.transform(x,self.inv),y,active,periodic,L)
        a+=self.transform(y,self.L)


def fill(graph,arrays):
    """Populate only targets. All sources are active, so this is in-place."""
    for a,mask,ops in zip(arrays,graph.targets,graph.edges):
        receiver=np.empty((mask.sum(),4,4))
        for op in ops:
            if len(op.dst):receiver[op.dst]=op.single(arrays)
        a[mask]=receiver


def laplacians(fields,graph,borrowed):
    first=[]
    for f,(u,_) in zip(fields,borrowed):
        b=np.zeros_like(u)
        if hasattr(f.lap,'prepare'):f.lap.prepare(f.G,u,f.active)
        f.lap(u,b,f.active,f.periodic,f.viscosity/f.h)
        first.append(b)
    fill(graph,first)
    return first


class Field:
    """Store U=g-G0, W=g_s-V0. U_s=V0+W, not W."""
    def __init__(self,frame,chart,site,pair,*,graph=None):
        self.chart=chart
        self.site=site
        self.h=h=site.dx if graph is not None else site.mesh.dx
        self.periodic=chart==0
        self.frame=frame
        active=self.active=graph.active[chart] if graph is not None else np.ones(site.xyz.shape[:3],bool)
        needed=active|graph.targets[chart] if graph is not None else active
        self.needed=needed
        shape=active.shape+(4,4)
        self.G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),shape).copy()
        self.V,self.Q,self.T=(np.zeros(shape) for i in range(3))
        U,W=np.zeros(shape),np.zeros(shape)
        u,w=pair
        grad=_grad(u,h,self.periodic,active)
        mask=None
        if chart==0:mask=graph.retimed
        if chart==1:mask=graph.disk_halo
        error=rate_error=0.
        loc=np.flatnonzero(needed)
        for start in range(0,len(loc),8192):
            k=np.unravel_index(loc[start:start+8192],active.shape)
            x=site.xyz[k]
            kw={} if mask is None else dict(retimed=mask[k])
            self.G[k],self.V[k],self.Q[k],self.T[k]=frame.anchor(chart,x,**kw)
            J,H=frame.jet(chart,x,**kw)
            dg=np.concatenate((w[k][:,None],grad[k]),axis=1)
            value,d=at.pullback(u[k],dg,J,H)
            U[k],W[k]=value,d[:,0]
            back,bt=at.pullback(value,d,*at.inverse_jet(J,H))
            error=max(error,peak(back-u[k]))
            rate_error=max(rate_error,peak(bt-dg))
        self.initial=U,W
        self.audit=dict(metric=error,derivative=rate_error,cells=int(active.sum()))
        if not all(np.isfinite(a).all() for a in (self.G,self.V,self.Q,self.T,U,W)):
            raise ArithmeticError('invalid stationary Cauchy data')
        self.boundary=fb.Boundary(active.shape,h) if graph is None else None
        self.ref=self.G,self.V,self.T,self.Q
        if self.periodic:self.ref=tuple(bg._periodic(a,1) for a in self.ref)
        i=np.nonzero(np.any(self.T!=0.,axis=(-1,-2)))
        self.matter=i
        inv=np.linalg.inv(self.G[i])
        self.cold=(inv@self.T[i]@inv)*np.sqrt(-np.linalg.det(self.G[i]))[...,None,None]

    def check(self,state):
        return topology._metric(self.G,state[0],self.active)

    lap=staticmethod(_lap)
    fourth=1.
    gauge_rate=viscosity=0.
    balance=True
    damping=.5

    def rhs(self,state,dense,incident=None,*,diffusion=None):
        u,w=state
        G=self.G+u
        V=self.V+w
        T=self.T
        if dense is not None:
            rho=dense.copy()
            rho[self.matter]+=self.cold
            j=np.nonzero(np.any(rho!=0.,axis=(-1,-2)))
            T=np.zeros_like(rho)
            T[j]=_covariant(G[j],rho[j])
        if self.periodic:
            a,q=bg.gh.rhs(*(bg._periodic(f,1) for f in (G,V,T)),self.h,self.ref,stationary=True,
                          active=bg._periodic(self.active,1),balance=self.balance,
                            gauge_rate=self.gauge_rate,damping=self.damping)
            a=a[:,:,1:-1].copy()
        else:
            a,q=bg.gh.rhs(G,V,T,self.h,self.ref,stationary=True,active=self.active,balance=self.balance,
                          gauge_rate=self.gauge_rate,damping=self.damping)
        if self.viscosity:
            # Eliminate the auxiliary velocity Pi = u_s - D u from
            # (d_s-D)^2 u. Keep u_s itself as the ray and restart variable.
            L=self.viscosity/self.h
            b=diffusion
            if b is None:
                b=np.zeros_like(a)
                if hasattr(self.lap,'prepare'):self.lap.prepare(self.G,u,self.active)
                self.lap(u,b,self.active,self.periodic,L)
            self.lap(V,a,self.active,self.periodic,2.*L)
            # An optional multiple of h^2 times the fourth derivative
            # changes grid dispersion but leaves the continuum RHS intact.
            if self.fourth:self.lap(b,a,self.active,self.periodic,-L*self.fourth)
        if self.chart==3:radiation.response(self.site,G,V,a)
        if self.boundary is not None:
            # The boundary polynomial acts on differences from the same
            # spatial anchor. The local incident data include the initial
            # extrinsic curvature in the derivative of the total field.
            edge,stats=self.boundary.rhs(u,V,G,incident)
            a[self.boundary.edge]=edge
            q.update(stats)
        V[~self.active]=0.
        a[~self.active]=0.
        return (V,a),q

    def sample(self,U,x):
        """The analytic part is always evaluated on the anchor slice."""
        if self.periodic:
            u,d=bg.mesh.gather(bg._periodic(U,2),x,self.h,self.site.ring.origin)
        else:
            u,d=proj.gather(U,x,self.h,self.site.origin)
        g,grad=self.frame.spatial(self.chart,x)
        return g+u,grad+d


class Coupler:
    """Time independent contact-patch to collar/disk changes of spatial basis."""
    def __init__(self,bundle,graph,c):
        grid=bundle.grid
        self.c=c
        self.graph=graph
        self.ring=not c.mesh.tangent
        self.index=0 if self.ring else 1
        self.site=site=graph.sites[self.index]
        self.h=site.dx
        x=c.xyz.reshape(-1,3)
        self.x=x.copy()
        self.L=np.broadcast_to(np.eye(4),(len(x),4,4))
        self.H=None
        if self.ring:
            self.L=self.L.copy()
            self.H=np.zeros((len(x),4,4,4))
            for host in (-1,1):
                m=np.where(x[:,2]>=0.,1,-1)==host
                if not m.any():continue
                E=np.column_stack((np.full(int(m.sum()),grid.rim.lab_clock(grid.s)),x[m]))
                s,X,J,K=grid.rim.inverse(E,host)
                if max(peak(s-grid.s),peak(J[:,0,1:]))>2.e-12:
                    raise ValueError('non-simultaneous coupling slice')
                self.x[m]=X@grid.inv[1:,1:]
                self.L[m]=product(grid.inv@J)
                self.H[m,1:,1:,1:]=np.einsum('ij,njkl->nikl',grid.inv[1:,1:],K[:,1:,1:,1:])
            self.x[:,2]%=grid.ring.length
        edge=fb.Boundary(c.xyz.shape[:3],c.mesh.dx)
        self.ids=edge.ids
        self.scale=(c.mesh.dx/self.h)**3
        self.q=(self.x[self.ids]-site.origin)/self.h
        if self.ring:self.q[:,2]%=site.nz
        valid=graph.active[self.index]|graph.targets[self.index]
        changed=graph.retimed if self.ring else graph.disk_halo
        if changed is not None:valid=valid&~changed
        vertices,frac=fb._corners(self.q,valid.shape,self.ring)
        if not valid.ravel()[vertices].all():raise ValueError('no same-s parent stencil for boundary')
        self.valid=valid
        self.nodes,inv=np.unique(vertices.ravel(),return_inverse=True)
        self.inverse=inv.reshape(vertices.shape)
        self.weights=np.stack(at._basis(frac.T)[0],axis=-1)
        self.slope=np.stack(at._basis(frac.T)[1],axis=-1)/self.h

    def incident(self,fields,reference):
        u,w=fields[self.index]
        C=fb._coefficients(u,w+reference.V,self.valid,self.nodes,0,self.ring)
        y,d=fb._combine(C.reshape(len(self.nodes),8,2,4,4),self.inverse,self.weights,self.slope)
        if self.ring:
            _,d=at.pullback(y,d,self.L[self.ids],self.H[self.ids])
        return d

    def transmit(self,S):
        flat=S.reshape(-1,4,4)
        ids=np.flatnonzero(np.any(flat,axis=(1,2)))
        if not len(ids):return {}
        L=self.L[ids]
        amount=self.scale*(L@flat[ids]@L.swapaxes(1,2))
        x=self.x[ids]
        if self.ring:
            m=self.site.ring
            z=m.deposit(x,amount)
            R=np.diag([1.,1.,1.,-1.])
            flipped=x.copy()
            flipped[:,2]=(-flipped[:,2])%m.length
            z+=m.deposit(flipped,R@amount@R)
        else:
            z=np.zeros_like(self.site.G)
            bg.mesh.scatter(z,x,self.h,self.site.origin,amount)
        return self.graph.distribute(z,receiver=self.index)

