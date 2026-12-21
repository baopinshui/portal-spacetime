"""A Cartesian central disk coupled to the curved inward collar.

The two representations overlap in vacuum. Both are on the same s, and
their spatial transition is independent of s. A ghost value and its time
derivative consequently use the same covariant matrix. Never extrapolate
the angular coordinate to the disk axis.

This closes the *radial* interface. The axial ends and distant laboratory
boundaries still need live exterior data in a global run.
"""
import numpy as np
from numba import njit
if __package__:
    from . import impact_bridge_grid as bg, impact_bridge_volume as vol
else:
    import impact_bridge_grid as bg,impact_bridge_volume as vol

at=bg.at


@njit
def _eval(arr,i,j,k,a,b,c):
    out=np.zeros((len(i),4,4))
    for n in range(len(i)):
        for p in range(6):
            for q in range(6):
                w=a[n,p]*b[n,q]
                for r in range(6):
                    t=w*c[n,r]
                    for u in range(4):
                        for v in range(4):
                            out[n,u,v]+=t*arr[i[n,p],j[n,q],k[n,r],u,v]
    return out


class Borrow:
    """Fixed C1 Hermite map. All stencils are inside live donor cells."""
    def __init__(self,source,x,J,ring):
        h=source.dx
        z=source.G.shape[2]
        q=(x-source.origin)/h
        if ring:q[:,2]=q[:,2]%z+3.
        n,m=source.G.shape[:2]
        axes=[at._axis(p,r) for p,r in zip(q.T,(n,m,z+6 if ring else z))]
        (i,a,_),(j,b,_),(k,c,_)=axes
        if ring:
            k=(k-3)%z
            if np.any((i<=0)|(i>=n-1)|(j<=0)|(j>=m-1)):
                raise ValueError('donor stencil reaches a collar ghost')
        else:
            if not source.inside[i[:,:,None],j[:,None,:]].all() or np.any((k<=0)|(k>=z-1)):
                raise ValueError('donor stencil reaches a disk ghost')
        self.args=i,j,k,a,b,c
        self.J=J

    def __call__(self,field):
        return at.tensor(_eval(field,*self.args),self.J)


def _face_event(rim,P,outward=False):
    """Map a Cartesian face to its own rest coordinates at s=0."""
    if rim.slicing is not None:
        E,J,H=_face_event(bg.bridge.Rim(rim.atlas),P,outward)
        S,L,K=rim.slicing.disk(0.,P)
        E[...,0]+=S
        return E,J@L,H+K
    if not outward:return rim.atlas.event(0.,P,0)
    a=rim.atlas
    p=rim.pair
    z=P[:,2]
    f,b,c=a.profile(z)
    u=abs(z)
    x=(u-p.a)/rim.span
    r=np.where((x>0.)&(x<1.),x,0.)
    w=np.where(x>=1.,1.,r**4*(35.-r*(84.-r*(70.-20.*r))))
    dw=140.*r**3*(1.-r)**3*np.sign(z)/rim.span
    ddw=420.*r*r*(1.-r)**2*(1.-2.*r)/rim.span**2
    E=np.column_stack((a.throat.contact+p.v*(f+2.*a.F0*w),P))
    K=np.broadcast_to(np.eye(4),(len(z),4,4)).copy()
    K[:,0,3]=p.v*(b+2.*a.F0*dw)
    H=np.zeros((len(z),4,4,4))
    H[:,0,3,3]=p.v*(c+2.*a.F0*ddw)
    return E,K,H


def _jacobian(rim,X,outward=False):
    """d(disk spatial coordinates, s) / d(collar, s) on the same slice."""
    if outward:
        if np.any(X[:,1]<=rim.pair.a):raise ValueError('outward face required')
        E=np.empty((len(X),4))
        J=np.empty((len(X),4,4))
        for side in (-1,1):
            mask=(np.where(X[:,0]>=0.,1,-1)==side)
            if not mask.any():continue
            p=rim.pair
            Y,L,_=rim.event(0.,X[mask],side)
            E[mask]=(Y-np.array([0.,side*p.b/2.,0.,side*p.d/2.]))@p.boost(-side).T
            J[mask]=p.boost(-side)@L
    else:E,J,_=rim.event(0.,X,0)
    ref,K,_=_face_event(rim,E[:,1:],outward)
    if np.max(abs(E-ref))>4.e-15:raise ValueError('different events at disk interface')
    L=np.linalg.solve(K,J)
    if (np.max(abs(L[:,0,:]-np.eye(4)[0]))>1.e-13 or
        np.max(abs(L[:,:,0]-np.eye(4)[0]))>1.e-13):
        raise ValueError('moving or tilted interpolation would require full jets')
    return E[:,1:],L


class Disk:
    """Cartesian evolution and both radial ghost maps. Units are metres."""
    def __init__(self,grid,*,radius=None,layers=8,ends=None,outward=False):
        if layers<5:raise ValueError('need at least five layers on each bank')
        self.grid=g=grid
        self.s=g.s
        self.steps=g.steps
        self.ends=ends
        self.outward=outward
        h=self.dx=g.dx
        r=g.rim
        p=r.pair
        a=r.atlas
        self.radius=p.R-5.*h if radius is None else float(radius)
        if not 5.*h<self.radius<p.R-np.sqrt(2.)*h:
            raise ValueError('insufficient disk overlap')
        M=int(np.ceil(self.radius/h))+2
        self.layers=int(layers)
        xy=h*np.arange(-M,M+1)
        z=h*np.arange(-layers,layers+1)
        self.xyz=np.stack(np.meshgrid(xy,xy,z,indexing='ij'),axis=-1)
        self.origin=self.xyz[0,0,0].copy()
        Y=self.xyz
        rho=np.hypot(Y[...,0],Y[...,1])
        self.inside=rho[:,:,0]<=self.radius
        self.active=(rho<=self.radius)&(abs(Y[...,2])<layers*h)
        self.boundary=(rho>self.radius)&(rho<=self.radius+np.sqrt(2.)*h)
        # The common clock profile depends only on xi, even on the square
        # padding outside the physical disk. Only the cylinder is evolved.
        axis=np.column_stack((np.zeros((len(z),2)),z))
        _,J,_=_face_event(r,axis,outward)
        G=at.tensor(bg.inc.ETA,J)
        self.G=np.broadcast_to(G,Y.shape[:-1]+(4,4)).copy()
        if r.slicing is not None:
            # The lab Y coordinate is shared by the two mouths, so the
            # extra time tilt is independent of the disk's x coordinate.
            _,L,_=r.slicing.disk(0.,Y[:1])
            self.G[:]=at.tensor(self.G[:1],L)
            if np.any(np.linalg.inv(self.G[0])[...,0,0]>=0.):
                raise ValueError('nonspacelike disk slicing')
        self.ref=(self.G,np.zeros_like(self.G),np.zeros_like(self.G),0.)
        self.state=np.zeros_like(self.G),np.zeros_like(self.G)
        self.source=None

        P=Y[self.boundary]
        I=np.where(P[:,2]>=0.,int(not outward),int(outward))
        x,y,w,_=bg.bridge.cartesian.inverse(I,*(P.T/r.h),r.D)
        X=r.h*np.column_stack((x,y,w))
        check,L=_jacobian(r,X,outward)
        if np.max(abs(P-check))>6.e-14:raise ValueError('radial ownership mismatch')
        self.out=Borrow(g,X@g.inv[1:,1:],np.linalg.inv(L@g.basis),True)

        # Supply the inward radial edge, away from either axial end.
        mask=np.zeros_like(g.halo)
        mask[1:-1,-1 if outward else 0]=True
        X=g.xyz[mask]@g.basis[1:,1:]
        P,L=_jacobian(r,X,outward)
        valid=abs(P[:,2])<(layers-3.)*h
        if not valid.any():raise ValueError('no live inward collar overlap')
        self.inward=mask.copy()
        self.inward[mask]=valid
        self.into=Borrow(self,P[valid],L[valid]@g.basis,False)
        self.radial_gap=float(self.radius-np.hypot(*P[valid,:2].T).max())

    def deposit(self,c,S):
        """Densitized stress in the simultaneous disk plateau, avoiding phi."""
        if self.outward or not c.mesh.tangent:raise ValueError('only a central patch belongs on the disk')
        vol._clock(self.grid.rim,c)
        x=c.xyz.reshape(-1,3)
        if np.any(np.hypot(x[:,0],x[:,1])>self.radius-2.*self.dx):
            raise ValueError('central source no longer lies in the inner disk')
        out=np.zeros_like(self.G)
        bg.mesh.scatter(out,x,self.dx,self.origin,
                        (S*(c.mesh.dx/self.dx)**3).reshape(-1,4,4))
        return out

    def save(self,path):
        if self.source is not None:raise ValueError('unfinished split exchange')
        with open(path,'xb') as f:
            np.savez(f,radius=self.radius,layers=self.layers,s=self.s,steps=self.steps,
                      ends=self.ends is not None,outward=self.outward,U=self.state[0],V=self.state[1])

    @classmethod
    def load(cls,grid,path,ends=None):
        with np.load(path,allow_pickle=False) as f:
            if bool(f['ends'])!=(ends is not None):
                raise ValueError('retain original axial exchange')
            if float(f['s'])!=grid.s or int(f['steps'])!=grid.steps:
                raise ValueError('disk and collar must be at the same event')
            d=cls(grid,radius=float(f['radius']),layers=int(f['layers']),ends=ends,
                  outward=bool(f['outward']) if 'outward' in f else False)
            for key,array in zip(('U','V'),d.state):
                x=f[key]
                if x.shape!=array.shape or x.dtype!=array.dtype or not np.isfinite(x).all():
                    raise ValueError('invalid Cartesian disk data')
                if x[~d.active].any():raise ValueError('unexpected extra disk owners')
                array[:]=x
        return d

    def exchange(self,s,state):
        """Live same-stage radial coupling. No cold data in either overlap."""
        U,V,D,P,A,B=state
        u,v=self.grid._guard(s,U,V)
        a,b=A.copy(),B.copy()
        if self.ends is None:
            for y in (a,b):
                y[:,:,0],y[:,:,-1]=2.*y[:,:,1]-y[:,:,2],2.*y[:,:,-2]-y[:,:,-3]
        else:
            mask=np.broadcast_to(self.inside[...,None],A.shape[:-2])&~self.active
            a[mask],b[mask]=self.ends(s,self.xyz[mask])
        a[self.boundary],b[self.boundary]=self.out(U),self.out(V)
        u[self.inward],v[self.inward]=self.into(A),self.into(B)
        return u,v,a,b


class Joined:
    """Shared Ralston stages, including independent radial transfers each stage."""
    advance=bg.Collar.advance

    def __init__(self,grid,disk):
        if disk.grid is not grid or disk.s!=grid.s or disk.steps!=grid.steps:
            raise ValueError('need matching disk and collar stages')
        self.grid,self.disk=grid,disk
        self.dx,self.s,self.steps=grid.dx,grid.s,grid.steps
        self.state=grid.state+disk.state

    def rhs(self,s,state):
        U,V,D,P,A,B=state
        d=self.disk
        g=self.grid
        u,v,a,b=d.exchange(s,state)
        rate,q=g._stage(u,v,D,P,V)
        G=d.G+a
        if d.source is None:T=d.ref[2]
        else:T=(G@d.source@G)/np.sqrt(-np.linalg.det(G))[...,None,None]
        acc,diag=bg.gh.rhs(G,b,T,d.dx,d.ref,damping=g.damping)
        acc[~d.active]=0.
        q['speed_max']=max(q['speed_max'],diag['speed_max'])
        q.update(disk_metric=bg._peak(a[d.active]),disk_from_ring=bg._peak(a[d.boundary]),
                 ring_from_disk=bg._peak(at.tensor(u[d.inward],g.inv)),
                 disk_end=bg._peak(a[:,:,(0,-1)]),disk_constraint=diag['constraint_max'])
        return (*rate,B,acc),q

    def commit(self):
        g=self.grid
        d=self.disk
        if max(g.s,d.s)>self.s:raise ValueError('cannot replace a newer slice')
        g.s=d.s=self.s
        g.steps=d.steps=self.steps
        g.state=self.state[:4]
        d.state=self.state[4:]
        return g
