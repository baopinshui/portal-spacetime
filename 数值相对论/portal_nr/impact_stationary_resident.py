"""Resident RK stages and material sampling for the fixed v17 atlas."""
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_stationary_atlas_gpu as atlas,impact_stationary_clock_gpu as clock
    from .impact_stationary_window import center
else:
    import impact_stationary_atlas_gpu as atlas,impact_stationary_clock_gpu as clock
    from impact_stationary_window import center

cp=atlas.cp
_i=np.int32
_null=atlas._null
_module=cp.RawModule(code=Path(__file__).with_suffix('.cu').read_text(encoding='utf8'),
                    options=('--fmad=false','--prec-div=true','--prec-sqrt=true'))


def _call(name,n,*args):
    if n:_module.get_function(name)(((n+127)//128,),(128,),args)


def _combine(x,k,h,b=None,c=None):
    y=cp.empty_like(x)
    _call('stage',x.size,x,k,_null if b is None else b,_null if c is None else c,
          np.float64(h),y,_i(x.size))
    return y


def _stage(pairs,k,h):
    return [tuple(_combine(u,v,h) for u,v in zip(p,q)) for p,q in zip(pairs,k)]


def _take(field,index):
    a=cp.empty((len(index),4,4),dtype=cp.float64)
    _call('take_rows',a.size,field,index,a,_i(a.size))
    return a.get()


class Outer:
    def __init__(self,f):
        b=atlas.sg.radiation.Boundary(f.site)
        ix=np.stack([np.ravel_multi_index(i,f.active.shape) for i in (b.edge,b.first,b.second)],axis=1)
        if np.any(np.isin(ix[:,1],ix[:,0])):raise ValueError('radiation stencil overlaps its output')
        self.idx=atlas._indices(ix)
        self.params=cp.asarray(np.column_stack((b.n,b.spacing,b.radius)),order='C')

    def update(self,g,v,a,f):
        status=cp.zeros(1,dtype=cp.int32)
        n=len(self.idx)
        _call('radiation',n,g,v,a,self.idx,self.params,*map(_i,f.active.shape[1:]),
              np.float64(f.h),_i(n),status)
        err=status.get()[0]
        if err&1:raise ValueError('spatial metric is not positive definite')
        if err&2:raise ValueError('non-Lorentzian metric')
        if err&4:raise ArithmeticError('far box has no outward coordinate cone')


class Sampling:
    """The material stencil need not equal the GH stencil on a chart seam."""
    def __init__(self,device,cloud,pairs):
        self.device=device
        self.cloud=cloud
        self.pairs=pairs
        self.deep=None
        self.rows=None

    def refresh(self):
        g=self.cloud.graph
        c=self.device
        changed=getattr(c,'cloud',None) is not self.cloud
        if getattr(c,'particle_deep',None) is not g.deep or changed:
            from types import SimpleNamespace
            # Both sets are receivers on chart 0. All donors are active.
            if changed:
                c.particle_boundary=atlas.Edges(SimpleNamespace(targets=[g.targets[0]],edges=[g.edges[0]]))
            c.particle_inset=atlas.Edges(SimpleNamespace(targets=[g.deep],edges=[g.inset]))
            c.cloud=self.cloud
            c.particle_deep=g.deep
        U=[u for u,w in self.pairs]
        U[0]=atlas._pack(U[0],0)
        V=[atlas._pack(w,0,m.v0) for (u,w),m in zip(self.pairs,c.charts)]
        for edge in (c.particle_boundary,c.particle_inset):
            edge.fill(U)
            edge.fill(V)
        self.u,self.v=U[0],V[0]
        window=self.cloud.window
        if window:
            from types import SimpleNamespace
            if getattr(c,'window_rows',None) is not window.rows:
                c.window_edges=atlas.Edges(SimpleNamespace(targets=[window.mask],edges=[window.rows]))
                c.window_rows=window.rows
            self.u=center(U[0],window.shape,cp)
            self.v=center(V[0],window.shape,cp)
            c.window_edges.fill(U,self.u)
            c.window_edges.fill(V,self.v)
            self.rows=window.rows
        self.deep=g.deep

    def sampler(self,run,f):
        pending=run._endpoint_reference
        drift=[]
        def evaluate(t,x,value_only=False,keep=False,first=False):
            self.cloud.support(x)
            window=self.cloud.window
            if self.deep is not self.cloud.graph.deep or (window and self.rows is not window.rows):
                self.refresh()
            n=len(x)
            count=n*16
            status=cp.zeros(1,dtype=cp.int32)
            size=count if value_only else 4*count
            u,v=cp.empty(size),cp.empty(size)
            _call('spline',count,cp.asarray(x,order='C'),self.u,self.v,u,v,_i(n),
                  *map(_i,self.u.shape[:3]),np.float64(f.h),*map(np.float64,(window or f.site).ring.origin),
                  _i(not value_only),status)
            if keep:
                if first:
                    pending.clear()
                    drift.clear()
                g,dg=clock.sample(f.frame,x,device=True,drift=drift)
                pending.append((x.copy(),g,dg))
                run.solid._last_transport=(f.frame,pending,drift)
            elif value_only:
                g=clock.sample(f.frame,x,True,True)
                dg=None
            elif pending and np.array_equal(x.view(np.uint64),pending[0][0].view(np.uint64)):
                _,g,dg=pending.pop(0)
            else:
                pending.clear()
                g,dg=clock.sample(f.frame,x,device=True)
            out=cp.empty(count if value_only else count*5)
            _call('predictor',count,g,_null if value_only else dg,u,v,np.float64(t-run.s),
                  out,_i(count),_i(not value_only))
            a=out.get()
            if status.get()[0]:raise ArithmeticError('material point outside the common metric')
            live=a[:count].reshape(n,4,4)
            return live if value_only else (live,a[count:].reshape(n,4,4,4))
        def sample(t,x):return evaluate(t,x)
        sample.values=lambda t,x,keep,first:evaluate(t,x,True,keep,first)
        return sample


class Step:
    """All RK stages share the immutable atlas and a single initial upload."""
    def __init__(self,device,fields,pairs):
        self.device=device
        self.fields=fields
        self.pairs=[(cp.asarray(x,order='C'),cp.asarray(y,order='C')) for x,y in pairs]

    def rates(self,sources,stage=None):
        if stage is None:
            # Halo updates must never affect the base for the final sum.
            stage=[(atlas._pack(u,0),atlas._pack(w,0)) for u,w in self.pairs]
        return self.device.rates(self.fields,stage,sources,resident=True)

    def finish(self,k1,b,deltas,dt,need_mid):
        mid=_stage(self.pairs,k1,.5*dt)
        k2,info=self.rates(b,mid)
        # The impulsive source uses the mid-step metric, including no
        # perturbation on inactive nodes. Exchange only changes ghosts.
        midpoint=[(u,None) for u,w in mid] if need_mid else None
        del mid
        third=_stage(self.pairs,k2,.75*dt)
        k3,end=self.rates(deltas,third)
        del third
        out=[tuple(_combine(x,z,dt/9.,y,w) for x,z,y,w in zip(*group))
             for group in zip(self.pairs,k1,k2,k3)]
        return out,midpoint,info,end

def _occupied(x):
    n=x.size//16
    live=cp.empty(n,cp.uint8)
    _call('occupied',n,x,live,_i(n))
    return live.get().reshape(x.shape[:3])


def covariant(c,f,U,dense):
    # Preserve LAPACK's determinant rounding. Copy only metric rows
    # containing matter. The bulk stress arrays remain on the device.
    rho=atlas._pack(dense,0)
    if not hasattr(c,'cold'):
        c.matter=atlas._indices(np.ravel_multi_index(f.matter,f.active.shape))
        c.cold=cp.asarray(f.cold,order='C')
    _call('update',c.cold.size,rho,c.matter,c.cold,_i(c.cold.size))
    j=np.flatnonzero(_occupied(rho)&f.active)
    T=cp.zeros_like(rho)
    if len(j):
        idx=atlas._indices(j)
        g=f.G.reshape(-1,4,4)[j]+_take(U,idx)
        norm=np.sqrt(-np.linalg.det(g))
        _call('lower',len(j),cp.asarray(g,order='C'),rho,idx,cp.asarray(norm),T,_i(len(j)))
    return atlas._pack(T,1) if f.periodic else T


def sources(a,b):
    out={}
    for i in a.keys()|b.keys():
        t=cp.empty_like(a[i] if i in a else b[i])
        _call('source',t.size,a.get(i,_null),b.get(i,_null),t,_i(t.size))
        out[i]=t
    return out


def impulse(field,state,S,dst):
    j=np.flatnonzero(_occupied(S))
    if not len(j):return
    idx=atlas._indices(j)
    g=field.G.reshape(-1,4,4)[j]+_take(state,idx)
    load=_take(S,idx)
    tr=np.einsum('...ij,...ji->...',g,load)
    norm=np.linalg.inv(g)[...,0,0]*np.sqrt(-np.linalg.det(g))
    d=(tr[...,None,None]*g-2.*g@load@g)/norm[...,None,None]
    _call('update',d.size,dst,idx,cp.asarray(d,order='C'),_i(d.size))


def synchronized(device,values):
    metrics=[]
    output=[]
    for c,(u,w) in zip(device.charts,values):
        n=len(c.indices)
        lower=cp.empty((2,n),cp.float64)
        error=cp.zeros(1,cp.int32)
        _call('metric_check',n,c.G,u,c.indices,_i(n),lower,error)
        status=error.get()[0]
        if status&1:raise ArithmeticError('nonpositive spatial metric')
        if status&2:raise ArithmeticError('no regular common time on the live metric')
        metrics.append(tuple(map(float,lower.get().min(axis=1))))
        output.append((u.get(),w.get()))
    return output,metrics


def deposit(run,x,amount,*,subtract=False,fraction=1.,previous=None):
    if __package__:from .impact_stationary_deposit_gpu import gpu_deposit
    else:from impact_stationary_deposit_gpu import gpu_deposit
    window=run.particles.window
    g=window or run.origin.grid
    shape=window.shape if window else (g.size,g.size,g.nz)
    if 4<=g.nz<=1020 and g.size<=1024 and shape[0]*shape[1]*(g.nz+4)<2**27:
        value=gpu_deposit(shape,x.reshape(-1,3),g.dx,g.ring.origin,amount,device=True)
    else:
        value=cp.asarray((window or g.ring).deposit(x,amount))
    if not subtract:return value
    device=run._atlas()
    if not hasattr(device,'cold'):device.cold=cp.asarray(run.cold,order='C')
    if window:
        device.cold=center(device.cold,shape,cp)
        if previous is not None:previous=center(previous,shape,cp)
    _call('integrate',value.size,device.cold,value,_null if previous is None else previous,
          np.float64(fraction),_i(value.size))
    return value if previous is None else previous

