"""Galerkin pair for material loads on 2:1 Cartesian subdomains.

Only a direct collar-to-Cartesian transfer can change levels. Evaluate
its angular line using the nested half-spacing trilinear basis. A fine
vertex receives its patch weight, and the remainder goes to the parent
shape at that same vertex. Parent trilinear fields therefore reproduce
exactly when the fine values are their trilinear interpolants.

distribute returns *disjoint* coarse and fine densitized increments.
complete adds the unresolved coarse load for use in a fine evolution.
The global coarse predictor still uses the original full load.
"""
from copy import copy
from types import SimpleNamespace
import numpy as np
from scipy.sparse import csr_matrix

if __package__:
    from . import impact_stationary_cloud as cloud,impact_stationary_line as line
else:
    import impact_stationary_cloud as cloud,impact_stationary_line as line

sg=cloud.sg


def _nested(active):
    """A virtual half-step node requires all its nonzero parent donors."""
    out=active
    for i in range(3):
        a=np.moveaxis(out,i,0)
        b=np.empty((2*len(a)-1,)+a.shape[1:],bool)
        b[::2]=a
        b[1::2]=a[1:]&a[:-1]
        out=np.moveaxis(b,0,i)
    return np.ascontiguousarray(out)


def _nodes(x,d,active,virtual,count):
    if count==0:return line.integrate(2.*x,2.*d,virtual)
    if count==1:return line.integrate(2.*x,np.zeros_like(x),virtual)
    # Match a pre-existing midpoint Cloud including its connected pairs.
    points=[x]
    use=[np.ones(len(x),bool)]
    live=use[0].copy()
    for k in range(1,count//2+1):
        pair=(x-k*d/count,x+k*d/count)
        for p in pair:live&=sg.ex._nodes(p,active,False)[0]
        if not live.any():break
        for p in pair:
            points.append(np.where(live[:,None],p,x))
            use.append(live.copy())
    p=np.stack(points,axis=1).reshape(-1,3)
    i,w=line.integrate(2.*p,np.zeros_like(p),virtual)
    w=w.reshape(len(x),len(points),-1)*np.stack(use,axis=1)[...,None]
    return i.reshape(len(x),-1),(w/w.sum((1,2),keepdims=True)).reshape(len(x),-1)


def _part(op,src,idx,w,rows,size):
    """One padded positive stencil for the receivers that use this level."""
    nz=w>0.
    if not nz.any():return []
    labels,r=np.unique(rows[nz],return_inverse=True)
    a=csr_matrix((w[nz],(r.ravel(),idx[nz])),shape=(len(labels),size))
    width=np.diff(a.indptr)
    u=np.repeat(np.arange(len(labels)),width)
    v=np.arange(a.nnz)-a.indptr[u]
    part=copy(op)
    part.src=src
    part.J,part.dst=op.J[labels],op.dst[labels]
    part.idx=np.broadcast_to(a.indices[a.indptr[:-1],None],
                             (len(labels),width.max())).copy()
    part.w=np.zeros_like(part.idx,float)
    part.idx[u,v],part.w[u,v]=a.indices,a.data
    return [part]


def _split(raw,op,base,count,blocks,virtual):
    geo=cloud.footprint(raw,base.sites,1)
    if geo is raw or raw.src not in blocks:return [op]
    x,d=geo
    src=raw.src
    # Coordinates below are in the half-step lattice, including the
    # closed support of one fine hat outside each patch's active nodes.
    reach=abs(d) if count!=1 else 0.
    mask=np.zeros(len(x),bool)
    for _,patch,offset in blocks[src]:
        mask|=((2.*x+reach>=offset-1)&(2.*x-reach<=offset+patch.shape)).all(1)
    if not mask.any():return [op]
    active=base.active[src]
    fine=virtual[src]
    idx,w=_nodes(x[mask],d[mask],active,fine,count)
    a,b=np.nonzero(w)
    rows=np.flatnonzero(mask)[a]
    points=np.column_stack(np.unravel_index(idx[a,b],fine.shape))
    load=w[a,b]
    taken=np.zeros_like(load)
    pieces=[]
    for donor,p,offset in blocks[src]:
        local=points-offset
        keep=((local>=0)&(local<p.shape)).all(1)
        if not keep.any():continue
        loc=tuple(local[keep].T)
        blend=p.weight[loc]
        taken[keep]+=blend
        index=np.ravel_multi_index(loc,p.shape)
        pieces+=_part(raw,donor,index,load[keep]*blend,rows[keep],p.active.size)
    if not pieces:return [op]
    if np.any(taken>1.):raise ValueError('overlapping fine source weights')
    # The dyadic nodal prolongation uses only 0, 1/2 and 1. Reverse it
    # explicitly, retaining the original parent's physical volume.
    coarse=points//2
    odd=points%2
    value=load*(1.-taken)/np.exp2(odd.sum(1))
    parent=[]
    for corner in np.ndindex(2,2,2):
        use=(odd>=corner).all(1)&(value>0.)
        if not use.any():continue
        index=np.ravel_multi_index(tuple((coarse[use]+corner).T),active.shape)
        parent.append((index,value[use],rows[use]))
    if parent:
        arrays=[np.concatenate(q) for q in zip(*parent)]
        pieces+=_part(raw,src,*arrays,active.size)
    if not mask.all():
        leftover=copy(op)
        for name in ('dst','J','idx','w'):setattr(leftover,name,getattr(op,name)[~mask])
        pieces.append(leftover)
    return pieces


def _density(J):
    """With J=d(donor)/d(receiver), use |det J| J^-1 rho J^-T."""
    return np.linalg.inv(J).swapaxes(-1,-2)*np.sqrt(abs(np.linalg.det(J)))[...,None,None]


def _density_ops(ops):
    result=[]
    for op in ops:
        if not len(op.dst):continue
        a=copy(op)
        a.J=_density(op.J)
        if hasattr(op,'readers'):
            a.readers=[(k,j,i,_density(B)) for k,j,i,B in op.readers]
        result.append(a)
    return result


def _window(p,x):
    """Quintic partition inside a complete quadratic collar stencil.

    Allow half a fine pitch inside the active faces. At that distance
    the outermost B-spline shape and its derivative both vanish. The
    window uses the next 1.5 pitches and is flat in the interior.
    """
    q=p.local(x)
    upper=np.asarray(p.shape)-1.-p.width
    left=q-p.width-.5
    right=upper-.5-q
    dist=np.minimum(left,right)
    keep=np.flatnonzero(np.all(dist>0.,axis=1))
    width=np.minimum(1.5,.5*(upper-p.width-1.))
    if not len(keep) or np.any(width<=0.):return None
    t=np.minimum(1.,dist[keep]/width)
    u=np.minimum(t,1.-t)
    a=u**3*(10.+u*(6.*u-15.))
    a=np.where(t<.5,a,1.-a)
    da=30.*(t*(1.-t))**2*np.sign(right[keep]-left[keep])/(p.h*width)
    return keep,a.prod(1),da*a[:,[1,2,0]]*a[:,[2,0,1]]


class Sources:
    """Material transfer for a fixed collection of non-overlapping patches."""

    def __init__(self,run,patches):
        self.run=run
        self.patches=tuple(patches)
        self.parent=run.particles
        self.base=base=run.graph
        self.count=getattr(self.parent,'count',1)
        self.coarse=base if self.parent is base else self.parent.graph
        self.n=len(base.sites)
        self.blocks={}
        sites=list(base.sites)
        for n,p in enumerate(self.patches):
            i=p.chart
            if i not in (0,1,2,3):raise ValueError('expected a stationary chart')
            site=base.sites[i]
            if p.h*2.!=site.dx:raise ValueError('expected 2:1 mesh spacing')
            start=(np.asarray(p.origin)-site.xyz[0,0,0])/p.h
            offset=np.rint(start).astype(int)
            if not np.allclose(offset,start,atol=1.e-10,rtol=0.):
                raise ValueError('fine lattice is not nested')
            if not np.all((p.weight>=0.)&(p.weight<=1.)&(p.active|(p.weight==0.))):
                raise ValueError('fine loads require active positive weights')
            self.blocks.setdefault(i,[]).append((n+self.n,p,offset))
            shape=tuple(p.shape)+(4,4)
            sites.append(SimpleNamespace(dx=p.h,state=(np.broadcast_to(0.,shape),)))
        # Chart zero is the material lattice. It uses direct particle
        # positions rather than the inter-chart angular line.
        self.virtual={i:_nested(base.active[i]) for i in self.blocks if i!=0}
        self.graph=a=copy(base)
        a.sites=tuple(sites)
        a.edges=list(base.edges)
        a.edges[0]=self._ops(base.edges[0],self.coarse.edges[0])
        self._refresh()
        self.halo={i:_density_ops(base.edges[i]) for i in self.blocks
                   if any(getattr(p,'requires_halo',True) for _,p,_ in self.blocks[i])}
        self.extra=None
        if 0 in self.halo:
            f=run.fields[0]
            # The parent's own spatial operator does not require all
            # triple diagonals that the Cartesian prolongation can use.
            need=np.zeros_like(f.active)
            for _,p,_ in self.blocks[0]:need[p.donor]=True
            mask=need&~f.needed
            if mask.any():self.extra=(mask,_density_ops(copy(base)._extension(mask)))

    def _ops(self,raw,ready):
        return [part for r,o in zip(raw,ready,strict=True)
                for part in _split(r,o,self.base,self.count,self.blocks,self.virtual)]

    def _refresh(self):
        self.graph.deep=self.base.deep
        self.graph.inset=self._ops(self.base.inset,self.coarse.inset)

    def support(self,x):
        if self.parent.support(x) or self.graph.deep is not self.base.deep:
            self._refresh()
            return True
        return False

    def gather(self,coarse,fine):
        """Collar residual for arrays in their respective chart bases."""
        arrays=tuple(coarse)+tuple(fine)
        if len(coarse)!=self.n or len(fine)!=len(self.patches):
            raise ValueError('need an array per chart and per refinement')
        out=arrays[0].copy()
        for mask,ops in ((self.graph.targets[0],self.graph.edges[0]),
                         (self.graph.deep,self.graph.inset)):
            if not ops:continue
            receiver=np.zeros((mask.sum(),4,4))
            for op in ops:
                if len(op.dst):receiver[op.dst]+=op.single(arrays)
            out[mask]=receiver
        return out

    def distribute(self,stress):
        """Exact volume-paired transpose, without a second coarse copy."""
        if self.graph.deep is not self.base.deep:self.support(np.empty((0,3)))
        missing=~(self.base.active[0]|self.base.targets[0]|self.graph.deep)
        missing&=np.any(stress!=0.,axis=(-1,-2))
        if missing.any():self.support(self.base.sites[0].xyz[missing])
        out=self.graph.distribute(stress)
        fine=[]
        for i,p in enumerate(self.patches):
            key=self.n+i
            fine.append(out.pop(key) if key in out else np.zeros(tuple(p.shape)+(4,4)))
        return out,tuple(fine)

    def complete(self,coarse,fine):
        """Fine RHS increments including the unresolved parent background."""
        if len(fine)!=len(self.patches):raise ValueError('missing fine load')
        values=[coarse.get(i,np.broadcast_to(0.,f.G.shape))
                for i,f in enumerate(self.run.fields)]
        for i,ops in self.halo.items():
            mask=self.base.targets[i]
            receiver=np.zeros((mask.sum(),4,4))
            for op in ops:receiver[op.dst]=op.single(values)
            values[i]=values[i].copy()
            values[i][mask]=receiver
        if self.extra is not None:
            mask,ops=self.extra
            receiver=np.empty((mask.sum(),4,4))
            for op in ops:receiver[op.dst]=op.single(values)
            values[0][mask]=receiver
        return tuple(value+p.prolong(values[p.chart]) for value,p in zip(fine,self.patches))

    def _collar(self,x):
        for donor,p,_ in self.blocks.get(0,()):
            entry=_window(p,x)
            if entry is not None:yield donor-self.n,p,*entry

    def deposit(self,X,amount):
        """Split signed integrated loads before any collar scatter.

        X is already wrapped by Solid.positions. amount is stage.stress
        or solid.cold, before division by a cell volume. Reverse the
        coarse and fine parts of the same position-dependent window
        used by sampler(direct=True). No halo receives a direct load.
        """
        g=self.base.sites[0]
        x=np.ascontiguousarray(X,dtype=float).reshape(-1,3)
        a=np.ascontiguousarray(amount,dtype=float).reshape(-1,4,4)
        if len(x)!=len(a):raise ValueError('one integrated tensor per particle')
        self.support(x)
        remaining=np.ones(len(x))
        fine=[np.zeros(tuple(p.shape)+(4,4)) for p in self.patches]
        for k,p,idx,alpha,_ in self._collar(x):
            remaining[idx]-=alpha
            value=a[idx]*(alpha/p.h**3)[:,None,None]
            sg.bg.mesh.scatter(fine[k],x[idx],p.h,p.origin,value)
        if np.any(remaining<0.):raise ValueError('overlapping collar particle windows')
        return g.ring.deposit(x,(a*remaining[:,None,None])/g.dx**3),tuple(fine)

    def source(self,state,stage,*,direct=False):
        """Smooth direct stress minus the same stationary cold scatter."""
        g=self.base.sites[0]
        x=self.run.solid.positions(state[0])
        if direct and 0 in self.blocks:
            m=self.run.solid
            if not hasattr(self,'_cold'):
                self._cold=self.deposit(m.positions(m.state0.X),m.cold)
            initial,offset=self._cold
            current,addition=self.deposit(x,stage.stress)
            coarse,fine=self.distribute(current-initial)
            return coarse,tuple(v+(a-b) for v,a,b in zip(fine,addition,offset))
        self.support(x.reshape(-1,3))
        return self.distribute(g.ring.deposit(x,stage.stress/g.dx**3)-self.run.cold)

    def sampler(self,fields,fine,t0=None,*,direct=False):
        """Return sample(t,x); both input levels hold (U,W) residuals."""
        t0=self.run.s if t0 is None else t0
        f=self.run.fields[0]
        cache=[]
        rates=[p.reference()[1]+w for p,(_,w) in zip(self.patches,fine)]
        def sample(t,x):
            if self.support(x):cache.clear()
            if not cache:
                u=self.gather([a for a,_ in fields],[a for a,_ in fine])
                b=self.gather([a.V+w for a,(_,w) in zip(self.run.fields,fields)],rates)
                cache[:]=[sg.bg._periodic(u,2),sg.bg._periodic(b,2)]
            u,du=sg.bg.mesh.gather(cache[0],x,f.h,f.site.ring.origin)
            v,dv=sg.bg.mesh.gather(cache[1],x,f.h,f.site.ring.origin)
            if direct:
                for k,p,idx,alpha,gradient in self._collar(x):
                    for field,value,derivative in ((fine[k][0],u,du),(rates[k],v,dv)):
                        y,dy=sg.bg.mesh.gather(field,x[idx],p.h,p.origin)
                        delta=y-value[idx]
                        # The spatial derivative of the window is part
                        # of the variational force at the level boundary.
                        derivative[idx]+=(alpha[:,None,None,None]*(dy-derivative[idx])
                                          +gradient[:,:,None,None]*delta[:,None])
                        value[idx]+=alpha[:,None,None]*delta
            g,dg=f.frame.spatial(0,x)
            dt=t-t0
            return g+u+dt*v,np.concatenate((v[:,None],dg+du+dt*dv),axis=1)
        return sample
