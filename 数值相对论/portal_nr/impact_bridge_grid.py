"""Free, coupled GH and two-phase evolution on a complete curved collar.

The two disk banks are connected through the whole signed material
coordinate. The azimuthal grid covers the entire circumference once.
All local states use increments from one static collar in the shared
time basis. No inlet data are injected at the core or at a chart cut.

This block carries the original collar's two phases. An incoming second
body, a contact force or another cold branch in its exterior overlap
must be supplied by the other block. It is not a substitute for the
simultaneous three-sector contact problem.
"""
from pathlib import Path
import math
import numpy as np
if __package__:
    from . import impact_mesh as mesh,impact_material as mat,impact_bridge as bridge
    from . import impact_gravity as gh,impact_atlas as at,impact_geometry as inc
else:
    import impact_mesh as mesh,impact_material as mat,impact_bridge as bridge
    import impact_gravity as gh,impact_atlas as at,impact_geometry as inc


def _peak(x):return float(np.max(abs(x),initial=0.))


def _periodic(x,n):
    return np.take(x,np.arange(-n,x.shape[2]+n)%x.shape[2],axis=2)


def _angular(x,transpose=False):
    # Paired asymmetric derivative. At nz=1 it annihilates all constants
    # exactly. Both shifts read the same periodic orientation.
    direction=-1 if transpose else 1
    return .25*(np.roll(x,-direction,axis=3)-x)+.75*(x-np.roll(x,direction,axis=3))


class Ring:
    """Centred quadrature of the material labels. Three signed coordinates."""

    def __init__(self,grid):
        n,z,h=grid.n,grid.nz,grid.dx
        self.dx=h
        self.basis=grid.basis
        self.length=h*z
        self.origin=grid.origin-np.array([0.,0.,2.*h])
        self.transfer=None
        self.heat=None
        u=(np.arange(n)-.5*(n-1))*h
        self.xyz=np.stack(np.meshgrid(u,u,np.arange(z)*h,indexing='ij'),axis=-1)
        X=self.xyz
        g,d,T=grid.reference(X)
        self.g0,self.dg0=g,d[...,1:,:,:]
        x,y=X[...,0]/grid.rim.h,X[...,1]/grid.rim.h
        C,Z=np.cos(x),np.cos(y)
        B=bridge.L-C
        P=1.+B*Z/grid.rim.D
        F=grid.basis[3,3]*P
        self.vol=B*F*h**3
        self.Q0=np.zeros(X.shape+(3,))
        self.Q0[...,0,0],self.Q0[...,1,1],self.Q0[...,2,2]=1.,1./B,1./F
        self.D=mesh.axis_D(n,h)
        self.c=grid
        f=np.hypot(C,bridge.L*Z)
        f+=8.*bridge.L*C*Z/f
        self.w=f/(1.+f-C)
        j,t=C/B,C*Z/(grid.rim.D+B*Z)
        self.coeff=.5*np.stack((-(j+t),j*(t-1.),t*(j-1.)),axis=-1)
        self.sign=np.array([1.,-1.])[:,None,None,None]
        v=np.zeros((2,)+X.shape)
        self.ref=mat.evaluate(g,self.Q0,v,self.w,self.coeff,self.sign)
        self.p0=self.ref.p
        self.bias=mat.velocity(g,self.Q0,self.p0,self.w,self.coeff,self.sign)
        self.force0=self.force(self.ref,self.dg0)
        density=2.*self.ref.dg.sum(axis=0)/grid.rim.h**2
        self.source_error=_peak(at.tensor((g@density@g)-T,grid.inv))
        if self.source_error>1.e-9:
            raise ValueError('cold stress inconsistent with tilted collar')
        self.scale=2.*self.vol[...,None,None]/(grid.rim.h**2*h**3)
        self.ref_scatter=self.scatter(np.broadcast_to(X,self.p0.shape),self.ref.dg)

    def gradient(self,D):
        return np.stack((mesh.along(self.D,D,1),mesh.along(self.D,D,2),
                         _angular(D)/self.dx),axis=-1)@self.Q0

    def force(self,a,dg):
        return self.elastic(a.dQ,self.vol)+np.einsum('...ij,...kij->...k',a.dg,dg)

    def elastic(self,derivative,vol):
        f=(derivative@self.Q0)*vol[...,None,None]
        div=(mesh.along(self.D.T,f[...,0],1)+mesh.along(self.D.T,f[...,1],2)
             +_angular(f[...,2],True)/self.dx)
        return div/self.vol[...,None]

    def scatter(self,x,dg):
        return self.deposit(x,self.scale*dg)

    def deposit(self,x,amount):
        c=self.c
        return mesh.periodic_deposit((c.size,c.size,c.nz),x.reshape(-1,3),
                                     self.dx,self.origin,amount.reshape(-1,4,4))

    def positions(self,D):
        x=self.xyz+D
        x[...,2]%=self.length
        return x

    def sample_material(self,U,D,clock=None):
        """Use one material geometry for the force and end-of-step heating."""
        if clock is not None:self=clock.reference(self)
        x=self.positions(D)
        Q=self.Q0+self.gradient(D if self.transfer is None else self.transfer.mean(D))
        inv,det=mat._inverse(Q)
        if not (det>0.).all():raise ArithmeticError('inverted collar material')
        u,du=mesh.gather(_periodic(U,2),x.reshape(-1,3),self.dx,self.origin)
        if D.any():
            g,d,_=self.c.reference(x)
            dg=d[...,1:,:,:]
            if clock is not None:g,dg=clock.current(x,g,dg)
        else:g,dg=self.g0,self.dg0
        G=g+u.reshape(x.shape[:-1]+(4,4))
        dg=dg+du.reshape(x.shape[:-1]+(3,4,4))
        return self,x,Q,inv,G,dg

    def evaluate(self,U,D,dP,clock=None):
        self,x,Q,inv,G,dg=self.sample_material(U,D,clock)
        v=mat.velocity(G,Q,self.p0+dP,self.w,self.coeff,self.sign,heat=self.heat)-self.bias
        a=mat.evaluate(G,Q,v,self.w,self.coeff,self.sign,heat=self.heat)
        if self.transfer is None:
            force=self.force(a,dg)-self.force0
            delta=self.scatter(x,a.dg)-self.ref_scatter
        else:
            force,delta=self.transfer.response(self,a,x,dg)
        # Inverse undeformed coordinate Jacobian, cone speeds per unit dx.
        gamma,gi,beta,lapse2,_=mat._metric(G)
        J=self.Q0@inv
        vel=beta+v
        adv=mat._mv(J,vel)
        wave=J@gi@J.swapaxes(-1,-2)
        vel2=mat._dot(vel,mat._mv(gamma,vel))/lapse2
        if not np.all(vel2<1.):raise ArithmeticError('noncausal collar material')
        rate=abs(adv).sum(axis=-1)+np.sqrt(lapse2*abs(wave).sum(axis=(-2,-1)))
        return delta,v,force,dict(speed_max=float(np.max(rate)),vmax=float(np.sqrt(vel2.max())),
                                  displacement=_peak(D),speed_change=_peak(v))


class Collar:
    """One shared domain. Exterior halos use live data supplied by exchange.

    exchange(s, physical_collar_xyz) must return (delta_g,d_s delta_g)
    in Rim coordinates. Without exchange the short test extrapolates
    two planes linearly at its outer guard and records radiation there.
    Only the causally isolated interior should then be interpreted.
    """
    def __init__(self,rim=None,*,n=12,nz=1,guard=12,s=0.,exchange=None,damping=.5):
        if not all(type(k) is int for k in (n,nz,guard)) or n<4 or nz<1 or guard<3:
            raise ValueError('need at least four material cells, three guard cells and a full azimuth')
        self.rim=rim=bridge.Rim() if rim is None else rim
        self.n,self.nz,self.guard=n,nz,guard
        self.s,self.steps=float(s),0
        self.exchange,self.damping=exchange,float(damping)
        self.dx=h=2.*rim.pair.a/n
        # This constant rescaling gives a periodic azimuth regardless
        # of n. It also permits a single-cell axisymmetric control.
        self.basis=np.diag([1.,1.,1.,2.*np.pi*rim.pair.R/(h*nz)])
        self.inv=np.linalg.inv(self.basis)
        self.size=m=n+2*guard
        x=(np.arange(m)-.5*(m-1))*h
        self.xyz=np.stack(np.meshgrid(x,x,h*np.arange(nz),indexing='ij'),axis=-1)
        self.origin=self.xyz[0,0,0].copy()
        b=np.ones((m,m,nz),bool)
        b[1:-1,1:-1]=False
        self.halo=b
        self.halo_xyz=self.xyz[b]@self.basis[1:,1:]
        G,_,T=self.reference(self.xyz[:,:,:1] if rim.slicing is None else self.xyz)
        self.G=np.broadcast_to(G,self.xyz.shape[:-1]+(4,4)).copy()
        self.T=np.broadcast_to(T,self.G.shape).copy()
        self.ref=(_periodic(self.G,1),np.zeros((m,m,nz+2,4,4)),_periodic(self.T,1),0.)
        self.ring=Ring(self)
        self.state=(np.zeros_like(self.G),np.zeros_like(self.G),
                    np.zeros_like(self.ring.p0),np.zeros_like(self.ring.p0))

    def reference(self,xyz,*,prepared=None,source=True,value_only=False):
        P=xyz@self.basis[1:,1:] if prepared is None else prepared.physical
        jet=None if prepared is None else prepared.meridian
        g,dg,T,_=self.rim.reference(P,meridian=jet,source=source,value_only=value_only)
        if prepared is not None or value_only:
            # The only non-unit basis entry is the azimuthal scale.
            g=at.tensor(g,self.basis)
            if dg is not None:
                scale=self.basis[3,3]
                dg[...,3,:]*=scale
                dg[...,:,3]*=scale
                dg[...,3,:,:]*=scale
        else:g,dg=at.pullback(g,dg,self.basis)
        return g,dg,at.tensor(T,self.basis) if source else None

    def _guard(self,s,U,V):
        u,v=U.copy(),V.copy()
        if self.exchange is not None:
            A,B=self.exchange(s,self.halo_xyz)
            if A.shape!=u[self.halo].shape or B.shape!=A.shape:
                raise ValueError('incomplete collar halo exchange')
            u[self.halo]=at.tensor(A,self.basis)
            v[self.halo]=at.tensor(B,self.basis)
        else:
            for x in (u,v):
                x[0],x[-1]=2.*x[1]-x[2],2.*x[-2]-x[-3]
                x[:,0],x[:,-1]=2.*x[:,1]-x[:,2],2.*x[:,-2]-x[:,-3]
        return u,v

    def rhs(self,s,state):
        U,V,D,dP=state
        u,v=self._guard(s,U,V)
        return self._stage(u,v,D,dP,V)

    def _stage(self,u,v,D,dP,V,*,route=None,material_u=None,clock=None):
        """Evaluate after the caller has supplied both fields' ghost values."""
        S,dD,dF,d=self.ring.evaluate(u if material_u is None else material_u,D,dP,clock)
        if route is not None:S=route(S)
        G=self.G+u
        T=self.T+(G@S@G)/np.sqrt(-np.linalg.det(G))[...,None,None]
        acc,q=gh.rhs(_periodic(G,1),_periodic(v,1),_periodic(T,1),
                     self.dx,self.ref,damping=self.damping)
        q['speed_max']=max(q['speed_max'],d.pop('speed_max'))
        q.update(d,guard=_peak(at.tensor(u[self.halo],self.inv)),
                 metric=_peak(at.tensor(u,self.inv)),source=_peak(at.tensor(T-self.T,self.inv)))
        # Halos are not additional physical states.
        return (V,acc[:,:,1:-1],dD,dF),q

    def advance(self,end,cfl=.35,*,initial=None):
        """One explicit Ralston step with current metric and material cones."""
        if not (np.isfinite(end) and self.s<end and 0.<cfl<1.):
            raise ValueError('invalid time interval or CFL')
        s,y=self.s,self.state
        k1,q=self.rhs(s,y) if initial is None else initial
        dt=min(end-s,cfl*self.dx/q['speed_max'])
        if s+dt<=s:raise ArithmeticError('time step unresolved')
        def plus(h,r):return tuple(a+h*b for a,b in zip(y,r))
        k2,p=self.rhs(s+.5*dt,plus(.5*dt,k1))
        k3,r=self.rhs(s+.75*dt,plus(.75*dt,k2))
        self.state=tuple(u+(dt/9.)*(2.*a+3.*b+4.*c) for u,a,b,c in zip(y,k1,k2,k3))
        self.s=end if dt==end-s else s+dt
        self.steps+=1
        return dict(s=self.s,dt=dt,**{k:max(q[k],p[k],r[k]) for k in q})

    def sample(self,xyz,*,full=True):
        """C1 interpolation of this stage on the collar. Azimuth is periodic."""
        P=bridge._array(xyz)
        x=P.reshape(-1,3)@self.inv[1:,1:]
        x[:,2]%=self.nz*self.dx
        origin=self.origin-np.array([0.,0.,3.*self.dx])
        u,v=self._guard(self.s,*self.state[:2])
        data=at._space(_periodic(u,3),x,origin,self.dx)
        delta=data[:,0].copy()
        data[:,0]=at._space(_periodic(v,3),x,origin,self.dx)[:,0]
        g,d=at.pullback(delta,data,self.inv)
        g=g.reshape(P.shape[:-1]+(4,4))
        d=d.reshape(P.shape[:-1]+(4,4,4))
        if full:
            A,B,_,_=self.rim.reference(P)
            g+=A
            d+=B
        return g,d

    def emit(self,xyz,host):
        """Sample one bank at physical events of the current common slice."""
        E,J,H=self.rim.event(self.s,xyz,host)
        I,K=at.inverse_jet(J,H)
        return (E,*at.pullback(*self.sample(xyz),I,K))

    def save(self,path):
        p=self.rim.pair
        thermal={} if self.ring.heat is None else dict(heat=self.ring.heat)
        with Path(path).open('xb') as f:
            bend=self.rim.slicing
            np.savez(f,n=self.n,nz=self.nz,guard=self.guard,s=self.s,steps=self.steps,
                      slicing=[] if bend is None else bend.parameters(),
                      pair=[p.R,p.a,p.b,p.d,p.v],atlas=[self.rim.atlas.core,self.rim.atlas.shoulder],
                      exchange=self.exchange is not None,damping=self.damping,
                      u=self.state[0],v=self.state[1],D=self.state[2],dP=self.state[3],**thermal)

    @classmethod
    def load(cls,path,exchange=None):
        with np.load(path,allow_pickle=False) as f:
            if bool(f['exchange'])!=(exchange is not None):
                raise ValueError('retain the original boundary exchange')
            core,shoulder=map(float,f['atlas'])
            a=at.Atlas(at.Pair(*map(float,f['pair'])),core=core,shoulder=shoulder)
            bend=None
            if 'slicing' in f and f['slicing'].size:
                if __package__:from .impact_bridge_slicing import Slicing
                else:from impact_bridge_slicing import Slicing
                bend=Slicing(a,*map(float,f['slicing']))
            q=cls(bridge.Rim(a,slicing=bend),n=int(f['n']),nz=int(f['nz']),guard=int(f['guard']),
                  s=float(f['s']),damping=float(f['damping']),exchange=exchange)
            q.steps=int(f['steps'])
            for name,data in zip(('u','v','D','dP'),q.state):
                x=f[name]
                if x.shape!=data.shape or x.dtype!=data.dtype or not np.isfinite(x).all():
                    raise ValueError('invalid collar field '+name)
                data[:]=x
            if 'heat' in f:
                heat=f['heat']
                if (heat.shape!=q.state[2].shape[:-1] or heat.dtype!=q.state[2].dtype
                        or not np.all(np.isfinite(heat)&(heat>=0.))):
                    raise ValueError('invalid collar internal energy')
                q.ring.heat=heat
        return q


class Banks:
    """Advance disjoint Cartesian banks and a curved core in one RK step.

    This uses the collar's common integration lattice. Cell ownership
    depends on the atlas alone. In the lab pieces components and their
    *grid* time derivatives are in the laboratory basis. All basis
    changes are stationary in s. The material coordinates stay in their
    original label frame, with no reinitialization upon crossing x=0.
    """
    advance=Collar.advance

    def __init__(self,grid):
        self.grid=grid
        self.s,self.steps,self.dx=grid.s,grid.steps,grid.dx
        X=grid.xyz@grid.basis[1:,1:]
        _,_,xi,valid=grid.rim.meridian(X)
        width=grid.rim.atlas.shoulder
        outer=grid.rim.pair.a+grid.rim.span
        edge=np.where(X[...,1]<0.,width,outer)
        own=valid&(abs(xi[...,0])>=edge)
        self.owner=np.where(own,np.sign(X[...,0]),0).astype(np.int8)
        self.masks=[]
        self.chart={}
        for host in (-1,0,1):
            mask=self.owner==host
            if not mask.any():raise ValueError('both banks and the core are required')
            self.masks.append(mask)
            if host:
                E,J,H=grid.rim.event(self.s,X[mask],host)
                if np.any(E[:,0]!=grid.rim.atlas.clock(self.s)):
                    raise ValueError('bank was assigned a different clock')
                d=J@grid.basis
                self.chart[host]=(d,np.linalg.inv(d))
        self.state=self.pack(grid.state)

    def pack(self,common):
        arrays=[]
        for host,mask in zip((-1,0,1),self.masks):
            pair=np.stack((common[0][mask],common[1][mask]))
            arrays.append(at.tensor(pair,self.chart[host][1]) if host else pair)
        return (*arrays,common[2].copy(),common[3].copy())

    def assemble(self,parts):
        common=np.empty((2,)+self.grid.G.shape)
        for host,mask,values in zip((-1,0,1),self.masks,parts[:3]):
            common[:,mask]=at.tensor(values,self.chart[host][0]) if host else values
        return common[0],common[1],parts[3],parts[4]

    def rhs(self,s,state):
        rate,info=self.grid.rhs(s,self.assemble(state))
        return self.pack(rate),info

    def commit(self):
        """Move the completed slice back to the collar for output or restart."""
        if self.grid.s>self.s:raise ValueError('would overwrite a newer collar state')
        self.grid.state=self.assemble(self.state)
        self.grid.s,self.grid.steps=self.s,self.steps
        return self.grid

    def receive(self,history,host,mask):
        """Import a supplied lab overlap without rescaling a physical time step.

        The same labels must already carry the corresponding material.
        Only the metric and its time derivative are transferred here.
        """
        if host not in (-1,1) or mask.shape!=self.owner.shape or np.any(self.owner[mask]!=host):
            raise ValueError('only owned lab overlap cells can be imported')
        if mask.dtype!=bool or not mask.any():raise ValueError('need a nonempty boolean mask')
        index=mask[self.owner==host]
        G=self.grid
        X=G.xyz[mask]@G.basis[1:,1:]
        u,d=G.rim.receive(history,self.s,X,host)
        I=self.chart[host][1][index]
        for k,y in enumerate((u,d[:,0])):
            self.state[host+1][k,index]=at.tensor(at.tensor(y,G.basis),I)
