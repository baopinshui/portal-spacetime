"""Common 3-D exterior, two Cartesian disk faces and one physical collar.

The nonlinear GH fields use a single smooth s, not equal row numbers in
different laboratory histories. Each subdomain supplies actual evolved
data at all RK stages. Interior stencils are exclusively borrowed from
live donors on the same slice. The finite outer box has a first-order
outgoing condition. Distances and times are in metres.
"""
import numpy as np
from pathlib import Path
if __package__:
    from . import impact_bridge_disk as central,impact_bridge_grid as bg
    from . import impact_bridge_exterior_exchange as exchange
    from . import impact_bridge_exterior_map as mapping
else:
    import impact_bridge_disk as central,impact_bridge_grid as bg
    import impact_bridge_exterior_exchange as exchange
    import impact_bridge_exterior_map as mapping


class Exterior:
    """The array basis is (s,X,Y,w); the public sampling basis is lab."""
    def __init__(self,grid,disk,*,dx=None,cut=None,outer=None,pad=None,half=None):
        if (disk.grid is not grid or disk.outward or grid.exchange is not None
                or disk.ends is not None or grid.s!=disk.s or grid.steps!=disk.steps):
            raise ValueError('need matching unsupplied collar and inner disk')
        self.grid=g=grid
        self.disk=disk
        self.s,self.steps=g.s,g.steps
        self.outward=central.Disk(g,radius=disk.radius,layers=disk.layers,outward=True)
        r=g.rim
        p=self.pair=r.pair
        a=p.a
        self.dx=H=float(.33*a if dx is None else dx)
        self.cut=float(a+1.485*H if cut is None else cut)
        self.outer=float(1.8*a if outer is None else outer)
        self.cap=.5*a
        if not 0.<H or not a<self.cut<self.outer:raise ValueError('invalid exterior resolution')
        gap=mapping.W(r,g.s,p.R)
        pad=float(1.2*a if pad is None else pad)
        if half is None:
            radii=np.array([p.R+p.b/2.,p.R,gap])+self.outer+pad
            half=np.ceil(radii/H).astype(int)
        self.half=tuple(map(int,half))
        if min(np.array(self.half)*H-np.array([p.R+p.b/2.,p.R,gap]))<self.outer+2.*H:
            raise ValueError('outer boundary reaches a transition stencil')
        x,y,w=(np.arange(-j,j+1)*H for j in self.half)
        self.w=w
        self.xyz=np.stack(np.meshgrid(x,y,w,indexing='ij'),axis=-1)
        self.origin=self.xyz[0,0,0].copy()
        if r.slicing is not None:
            # The two plateaux outside |X|=hi and the centre |X|<=lo
            # have exactly constant value and zero lateral derivatives.
            # Evaluate one physical representative of each plateau.
            lo,hi=mapping.lateral(r)
            label=np.where(abs(x)<=lo,0.,np.where(abs(x)>=hi,np.sign(x)*hi,x))
            _,ix,self.repeat=np.unique(label,return_index=True,return_inverse=True)
            self.profiles=self.xyz[ix]
        self.radial=tuple(np.hypot(x[:,None]-m*p.b/2.,y)-p.R for m in (-1,1))
        Y=g.xyz[:,:,:1]@g.basis[1:,1:]
        _,rho,xi,valid=r.meridian(Y)
        self.ring_valid=valid
        self.ring_y=rho[...,0]*np.sin(g.xyz[...,2]*g.basis[3,3]/p.R)
        self.ring_x=rho[...,0]*np.cos(g.xyz[...,2]*g.basis[3,3]/p.R)+np.sign(Y[...,0])*p.b*.5
        self.ring_height=xi[...,0]*np.sign(Y[...,0])
        self.ring_distance=np.hypot(np.maximum(0.,rho[...,0]-p.R),self.ring_height)
        self.state=tuple(np.zeros(self.xyz.shape[:-1]+(4,4)) for _ in range(2))
        self.source=None
        self._graph=None
        self.far=np.ones(self.xyz.shape[:-1],bool)
        self.far[1:-1,1:-1,1:-1]=False
        self.edge=tuple(np.argwhere(self.far).T)
        normals=np.sign(self.xyz[self.edge])*(abs(self.xyz[self.edge])==abs(self.origin))
        self.normal=normals/np.linalg.norm(normals,axis=-1)[:,None]

    @property
    def G(self):
        G=self.reference(self.s)[0]
        return np.broadcast_to(G,self.state[0].shape)

    def reference(self,s):
        r=self.grid.rim
        if r.slicing is None:return mapping.reference(r,s,self.w)
        x=self.profiles
        return tuple(a.reshape(x.shape[:3]+(4,4))[self.repeat] for a in
                     mapping.reference(r,s,x[...,2].ravel(),x[...,1].ravel(),x[...,0].ravel()))

    def graph(self,s):
        if self._graph is None or self._graph.s!=s:
            self._graph=exchange.Graph(self,s)
        return self._graph

    def vacuum(self,s):
        """Excise the solid and both flat disk cuts. Do not include an axis hole."""
        gap=mapping.W(self.grid.rim,s,self.xyz[0,:,:1,1])
        v=np.ones(self.xyz.shape[:-1],bool)
        for sign,rad in zip((-1,1),self.radial):
            z=abs(self.w-sign*gap)
            v&=np.hypot(rad[...,None],z)>=self.cut
            v&=(rad[...,None]>=0.)|(z>self.cap)
        return v

    def _query(self,s,xyz):
        if s!=self.s:raise ValueError('expected a live slice in the exterior')
        P=np.array(xyz,dtype=float,copy=True)
        if P.shape[-1:]!=(3,) or not np.isfinite(P).all():raise ValueError('invalid event')
        P=P.reshape(-1,3)
        P[:,2]*=self.pair.gamma
        q=(P-self.origin)/self.dx
        F=mapping.profile(self.grid.rim,abs(P[:,2])-mapping.W(self.grid.rim,s,P[:,1]))[:,0]
        live=self.graph(s).active[3]
        ok=(F==0.)&np.all((q>=2.)&(q<=np.array(live.shape)-3.),axis=1)
        if self.grid.rim.slicing is not None:
            ok&=abs(P[:,1])>=self.grid.rim.slicing.outer
        if ok.any():
            i,j,k=[bg.at._axis(y,n)[0] for y,n in zip(q[ok].T,live.shape)]
            ok[ok]=live[i[:,:,None,None],j[:,None,:,None],k[:,None,None,:]].all(axis=(1,2,3))
        return P,ok

    def contains(self,s,xyz):
        return self._query(s,xyz)[1].reshape(np.shape(xyz)[:-1])

    def sample(self,s,xyz,*,full=False,jet=False):
        """Lab residual and its d_T (or full dg). No temporal extrapolation."""
        P,ok=self._query(s,xyz)
        if not ok.all():raise ValueError('point is tilted or outside the live exterior stencil')
        U,V=self.state
        du=bg.at._space(U,P,self.origin,self.dx)
        u=du[:,0].copy()
        du[:,0]=bg.at._space(V,P,self.origin,self.dx)[:,0]
        G=self.pair.gamma
        I=np.diag([1./G,1.,1.,G])
        Y,J=bg.at.pullback(u,du,I)
        if full:Y+=bg.inc.ETA
        shape=np.shape(xyz)[:-1]
        return (Y.reshape(shape+(4,4)),J.reshape(shape+(4,4,4)) if jet
                else J[:,0].reshape(shape+(4,4)))

    def deposit(self,c,S,t,mirror=True):
        """Push a laboratory source into this independently integrated volume."""
        if c.mesh.tangent or c.pair!=self.pair:raise ValueError('exterior source frame')
        x=c.xyz.reshape(-1,3).copy()
        s=float(self.grid.rim.exterior_s(t))
        W=mapping.W(self.grid.rim,s,x[:,1])
        x[:,2]*=self.pair.gamma
        if np.any(mapping.profile(self.grid.rim,abs(x[:,2])-W)[:,0]!=0.):
            raise ValueError('tilted stress deposit needs a synchronized donor')
        I=np.diag([1./self.pair.gamma,1.,1.,self.pair.gamma])
        amount=(self.pair.gamma*(c.mesh.dx/self.dx)**3)*(I@S.reshape(-1,4,4)@I)
        out=np.zeros_like(self.state[0])
        bg.mesh.scatter(out,x,self.dx,self.origin,amount)
        if mirror:
            R=np.diag([1.,1.,-1.,1.])
            x[:,1]*=-1.
            bg.mesh.scatter(out,x,self.dx,self.origin,R@amount@R)
        out[~self.vacuum(s)]=0.
        return out if out.any() else None

    def joined(self,grid,disk):return Joined(grid,disk,self)

    def radiation(self,G,V,acc):
        """First order outgoing characteristic condition for V at the far box."""
        n=self.normal
        i=self.edge
        inverse=np.linalg.inv(G[i])
        shift=-inverse[:,0,1:]/inverse[:,0,0,None]
        spatial=inverse[:,1:,1:]-inverse[:,0,0,None,None]*(shift[:,:,None]*shift[:,None,:])
        c=np.sqrt(-np.einsum('ni,nij,nj->n',n,spatial,n)/inverse[:,0,0])-(shift*n).sum(axis=1)
        if not np.all(c>0.):raise ArithmeticError('far box has no outward coordinate cone')
        v=V[i]
        gradient=np.zeros_like(v)
        for j in range(3):
            idx=list(i)
            idx[j]=idx[j]-np.sign(n[:,j]).astype(int)
            gradient+=abs(n[:,j,None,None])*(v-V[tuple(idx)])/self.dx
        r=np.linalg.norm(self.xyz[i],axis=-1)
        acc[i]=-c[:,None,None]*(gradient+v/r[:,None,None])

    def save(self,path):
        if self.source is not None:raise ValueError('unfinished exterior transfer')
        if self.s!=self.grid.s or self.disk.s!=self.s:raise ValueError('different slice times')
        with Path(path).open('xb') as f:
            np.savez_compressed(f,s=self.s,steps=self.steps,half=self.half,dx=self.dx,
                 cut=self.cut,outer=self.outer,U=self.state[0],V=self.state[1],
                 A=self.outward.state[0],B=self.outward.state[1])


def load(grid,disk,path):
    with np.load(path,allow_pickle=False) as f:
        if grid.s!=float(f['s']) or grid.steps!=int(f['steps']):
            raise ValueError('mismatched exterior time')
        e=Exterior(grid,disk,half=f['half'],dx=float(f['dx']),
                   cut=float(f['cut']),outer=float(f['outer']))
        for name,dst in zip(('U','V','A','B'),e.state+e.outward.state):
            x=f[name]
            if x.shape!=dst.shape or x.dtype!=dst.dtype or not np.isfinite(x).all():
                raise ValueError('bad exterior dataset '+name)
            dst[:]=x
        return e


def _pairs(y):return y[:2],y[4:6],y[6:8],y[8:10]


class Joined:
    """A shared explicit Ralston step. All transfers see the same RK stage."""
    def __init__(self,grid,disk,e):
        if (grid is not e.grid or disk is not e.disk or
            any(x.s!=e.s or x.steps!=e.steps for x in (grid,disk,e.outward))):
            raise ValueError('exterior needs a synchronized collar and disk')
        self.grid,self.disk,self.exterior=grid,disk,e
        self.dx,self.s,self.steps=grid.dx,grid.s,grid.steps
        self.state=grid.state+disk.state+e.outward.state+e.state
        self.graph=e.graph(self.s)

    def rhs(self,s,state):
        e=self.exterior
        g=self.grid
        graph=self.graph if self.graph.s==s else exchange.Graph(e,s,fixed=self.graph.active)
        fields=graph.exchange(_pairs(state))
        u,v=fields[0]
        D,P=state[2:4]
        # Child data stay fixed over this half flow, whereas the halo
        # tensor map and its transpose belong to the current RK stage.
        extra={} if self.disk.source is None else graph.distribute(self.disk.source,receiver=1)
        def route(S):
            for i,x in graph.distribute(S).items():
                extra[i]=x if i not in extra else extra[i]+x
            return extra.pop(0)
        material_u=graph.gather(u,_pairs(state),D)
        if graph.clock is not None:g,v=graph.clock.stage(g,v)
        rates,q=g._stage(u,v,D,P,state[1],route=route,
                         material_u=material_u,clock=graph.clock)
        rates[1][~graph.active[0]]=0.
        rates=list(rates)
        for i,tile in enumerate((self.disk,e.outward,e),1):
            a,b=fields[i]
            if i==3:
                h=e.dx
                R,Rt,Rtt=(np.broadcast_to(x,a.shape) for x in e.reference(s))
                G=R+a
                ref=(R,Rt,np.zeros_like(a),Rtt)
                dG=Rt+b
            elif i==1 and graph.disk_halo is not None:
                h=g.dx
                ref=mapping.disk_reference(tile,s,graph.disk_halo)
                G=ref[0]+a
                dG=ref[1]+b
            else:
                h=g.dx
                G=tile.G+a
                ref=tile.ref
                dG=b
            T=ref[2]
            source=None if i==1 else tile.source
            if i in extra:source=extra[i] if source is None else extra[i]+source
            if source is not None:
                T=(G@source@G)/np.sqrt(-np.linalg.det(G))[...,None,None]
            acc,d=bg.gh.rhs(G,dG,T,h,ref,damping=g.damping)
            acc[~graph.active[i]]=0.
            if i==3:e.radiation(G,b,acc)
            q['speed_max']=max(q['speed_max'],d['speed_max']*g.dx/h)
            label=('','inward','outward','exterior')[i]
            q[label+'_constraint']=d['constraint_max']
            q[label+'_metric']=bg._peak(a[graph.active[i]])
            q[label+'_incoming']=bg._peak(a[graph.targets[i]])
            rates.extend((_pairs(state)[i][1],acc))
        q.update(ring_incoming=bg._peak(u[graph.targets[0]]),far=bg._peak(fields[3][0][e.far]))
        return tuple(rates),q

    def advance(self,end,cfl=.35,*,initial=None):
        row=bg.Collar.advance(self,end,cfl,initial=initial)
        # Cell ownership changes only between completed stages. Populate
        # any newly uncovered cell from the old live donor on this slice.
        old=self.graph
        new=self.exterior.graph(self.s)
        grow=[b&~a for a,b in zip(old.active,new.active)]
        if any(m.any() for m in grow):
            joined=exchange.Graph(self.exterior,self.s,fixed=old.active)
            borrowed=joined.exchange(_pairs(self.state))
            for i,m in enumerate(grow):
                if (m&~old.targets[i]).any():raise ArithmeticError('interface crossed its stencil')
                for data,halo in zip(_pairs(self.state)[i],borrowed[i]):data[m]=halo[m]
        for i,(a,b) in enumerate(zip(old.active,new.active)):
            lost=a&~b
            if lost.any():
                for data in _pairs(self.state)[i]:data[lost]=0.
        self.graph=new
        row['new_cells']=sum(int(m.sum()) for m in grow)
        return row

    def commit(self):
        e=self.exterior
        g=self.grid
        if max(x.s for x in self.graph.sites)>self.s:raise ValueError('newer exterior state')
        for t,pair in zip(self.graph.sites,_pairs(self.state)):
            t.s,t.steps=self.s,self.steps
            t.state=pair
        g.state=self.state[:4]
        return g
