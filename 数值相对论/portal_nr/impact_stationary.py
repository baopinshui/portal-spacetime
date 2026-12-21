"""Coupled Cauchy evolution on the continuation atlas.

The incoming Bundle is the immutable reference slice. Its time, grid,
label axes and cut maps are never advanced. All live fields are held
separately, including the uncovered material of the whole periodic rim.
"""
from copy import copy,deepcopy
from functools import partial
from types import SimpleNamespace
import os
import numpy as np

if __package__:
    from . import impact_stationary_grid as sg, impact_stationary_matter as matter
    from . import impact_stationary_flux as flux, impact_ring_heat as heat
else:
    import impact_stationary_grid as sg, impact_stationary_matter as matter
    import impact_stationary_flux as flux, impact_ring_heat as heat

cs,mat,peak=sg.cs,sg.mat,sg.peak


def _add(dst,packets):
    for k,a in packets.items():
        if k in dst:dst[k]+=a
        else:dst[k]=a.copy()


def _plus(a,d,h):
    return tuple(x+h*y for x,y in zip(a,d))


def _heat_path(grid,bonds,*,device=False):
    h,n=grid.dx,grid.nz
    parallel=grid.size**2*n>=32000 and os.getenv('PORTAL_NR_V17_BACKEND')!='reference'
    if (parallel and n>=6 and grid.size<32768 and os.getenv('PORTAL_NR_V17_HEAT')!='cpu'
            and isinstance(bonds,(list,tuple)) and sum(len(x) for x,_,_ in bonds)>=220000):
        if __package__:from .impact_stationary_heat_gpu import stress
        else:from impact_stationary_heat_gpu import stress
        result=stress(grid,bonds,device=device)
        if result is not None:return result
    nx,ny,_=getattr(grid,'shape',(grid.size,grid.size,n))
    raw=np.zeros((nx,ny,n+6,3,3))
    origin=grid.origin-np.array([0.,0.,3*h])
    scale=1./(grid.rim.h**2*h**3)
    if parallel:
        if __package__:from .impact_stationary_heat import deposit,symmetric
        else:from impact_stationary_heat import deposit,symmetric
    for x,y,J in bonds:
        if not len(x):continue
        if parallel and deposit(raw,x,y,J,origin,h,scale):continue
        cs._periodic_paths(raw,x,y,J,origin,h,scale)
    for k in range(3):
        for j in (k,k+n+3):raw[:,:,3+(j-3)%n]+=raw[:,:,j]
    if parallel:return symmetric(raw,np.empty((nx,ny,n,4,4)))
    S=np.zeros((nx,ny,n,4,4))
    z=raw[:,:,3:3+n]
    S[...,1:,1:]=.5*(z+z.swapaxes(-1,-2))
    return S


class WholeRim:
    """The same partition of reference volume on both sides of handoff."""
    def __init__(self,run):
        b=run.origin
        self.grid=g=b.grid
        self.field=run.fields[0]
        self.graph=run.graph
        mo=cs.vol.Mosaic(g)
        for c in b.children:mo.attach(c)
        mo.restrict()
        self.parts=list(mo.regions.values())
        self.coverage=mo.audit()
        self.remaining=mo.remaining
        self.frac=mo.remaining/mo.vol
        self.m=m=copy(g.ring if self.graph.clock is None else self.graph.clock.reference(g.ring))
        m.transfer=None
        self.refs={c:c.material.x+c.t*c.material.v0 for c in b.children}
        self.ids={c:i for i,c in enumerate(b.children)}
        x=m.xyz.reshape(-1,3)
        G=run.frame.spatial(0,x)[0].reshape(m.g0.shape)
        m.bias=mat.velocity(G,m.Q0,m.p0,m.w,m.coeff,m.sign)
        a=mat.evaluate(G,m.Q0,m.bias,m.w,m.coeff,m.sign)
        self.cold=m.scatter(np.broadcast_to(m.xyz,m.p0.shape),self.frac[...,None,None]*a.dg)
        self.body=matter.old_balance(m.ref,m.Q0,m.g0,m.dg0)
        self.elastic=a.dQ

    def mean(self,D,children):
        m=self.m
        A=np.zeros_like(D)
        for r in self.parts:
            c=r.origin
            d=children[self.ids[c]][0]-self.refs[c]
            r.deposit(A,r.weights[:,None]*mat._mv(r.dual,d.reshape(2,-1,3)).reshape(-1,3))
        return self.frac[...,None]*D+mat._mv(m.Q0,A/m.vol[...,None])

    def adjoint(self,F):
        P=mat._mv(self.m.Q0.swapaxes(-2,-1),F)
        result=[None,None]
        for r in self.parts:
            i=self.ids[r.origin]
            q=r.momentum(P).reshape(F.shape[:1]+r.origin.mesh.shape[1:]+(3,))
            result[i]=q if result[i] is None else .5*(result[i]+q)
        return result

    def sample(self,fields,borrowed,state,children):
        m=self.m
        D=state[0]
        U=self.graph.gather(borrowed[0][0],fields[:4],D)
        X=m.positions(D)
        Q=m.Q0+m.gradient(self.mean(D,children))
        inv,det=mat._inverse(Q)
        if not (det>0.).all():raise ArithmeticError('folded whole-rim material')
        G,grad=self.field.sample(U,X.reshape(-1,3))
        return X,Q,inv,det,G.reshape(X.shape[:-1]+(4,4)),grad.reshape(X.shape[:-1]+(3,4,4))

    def rhs(self,fields,borrowed,state,children):
        D,P,e=state
        m=self.m
        X,Q,inv,det,G,grad=self.sample(fields,borrowed,state,children)
        V=mat.velocity(G,Q,m.p0+P,m.w,m.coeff,m.sign,heat=e)
        a=mat.evaluate(G,Q,V,m.w,m.coeff,m.sign,heat=e)
        delta=m.scatter(X,self.frac[...,None,None]*a.dg)-self.cold
        F=m.elastic(a.dQ-self.elastic,self.remaining)
        force=F+np.einsum('...ij,...kij->...k',a.dg,grad)-self.body
        gamma,gi,beta,lapse,_=mat._metric(G)
        J=m.Q0@inv
        w=V+beta
        v2=mat._dot(w,mat._mv(gamma,w))/lapse
        if not (v2<1.).all():raise ArithmeticError('noncausal whole-rim material')
        bound=abs(mat._mv(J,w)).sum(-1)+np.sqrt(lapse*abs(J@gi@J.swapaxes(-1,-2)).sum((-2,-1)))
        return (V,force,np.zeros_like(e)),self.adjoint(F),self.graph.distribute(delta),dict(
          rate=float(bound.max()/m.dx),peak_speed=float(np.sqrt(v2.max())),
          min_det=float(det.min()),max_displacement=peak(D))

    def wave(self,fields,state,children,dt,cfg):
        D,P,e=state
        m=copy(self.m)
        m.heat=e
        grid=SimpleNamespace(ring=m,state=(None,None,D,P),basis=self.grid.basis)
        X,Q,inv,det,G,_=self.sample(fields,self.graph.exchange(fields[:4]),state,children)
        bonds=[]
        bias=-self.field.frame.jet(0,X.reshape(-1,3))[0][:,1:,0].reshape(X.shape)
        q=heat.wave(grid,self.remaining,dt,cfg['heat_rate'],length=cfg.get('heat_length'),bias=bias,
                    sampled=(m,X,Q,float(det.min()),G),flux=lambda *a:bonds.append(a))
        return q,self.graph.distribute(_heat_path(self.grid,bonds)) if bonds else {}


class Patch:
    def __init__(self,run,c,i):
        self.c=c
        self.k=1. if c.mesh.tangent else c.pair.gamma
        self.f=run.fields[i+4]
        self.transfer=sg.Coupler(run.origin,run.graph,c)
        self.ref=c.material.x+c.t*c.material.v0
        self.cold=np.zeros_like(self.f.G)
        m=c.material
        # The initial material labels are frozen, not their future velocity.
        # S_new = k J^{-1} S_old J^{-T}, with J=d(old)/d(new).
        x=np.broadcast_to(self.ref,c.mesh.shape+(3,)).reshape(-1,3)
        old=((2./c.pair.h**2)*m.vol[...,None,None]*m.ref.dg).reshape(-1,4,4)
        for j in range(0,len(x),16384):
            part=slice(j,j+16384)
            J=self.f.frame.jet(self.f.chart,x[part])[0]
            I=np.linalg.inv(J)
            density=self.k*(I@old[part]@I.swapaxes(-1,-2))/self.f.h**3
            sg.proj.scatter(self.cold,x[part],self.f.h,c.origin,density)

    def stress(self,state,stage):
        rho=-self.cold
        x=state[0].reshape(-1,3)
        sg.proj.scatter(rho,x,self.f.h,self.c.origin,stage.stress.reshape(-1,4,4)/self.f.h**3)
        rho+=flux.correction(self.c,state,stage,self.f.frame)
        return rho

    def stage(self,t,state,fields,load):
        return matter.evaluate(self.c.material,state,lambda _,x:self.f.sample(fields[0],x),t,
                               rate_scale=self.k,parent_force=load)

    def evolve(self,t,dt,state,memory,fields,first,F):
        c=self.c
        bonds=[]
        midpoint=[]
        stamp,U=t,fields[0]
        def sample(s,x):
            nonlocal stamp,U
            if s!=stamp:
                stamp=s
                U=fields[0]+(s-t)*(fields[1]+self.f.V)
            return self.f.sample(U,x)
        def sample_source(s,a,stage):
            midpoint.append((a,self.stress(a,stage)))
        new,events,mem,q=matter.advance(c.material,state,sample,t,dt,initial=first,
           rate_scale=self.k,heat_rate=c.config['heat_rate'],heat_length=c.config.get('heat_length'),
           memory=memory,parent_force=F,deposit=sample_source,flux=lambda *a:bonds.append(a),
           wave_bias=partial(matter.wave_reference,self.f.frame,self.f.chart))
        return new,mem,q,midpoint[0],flux.impulses(c,dt,events,bonds)


class Evolution:
    def __init__(self,bundle,*,flow='transport'):
        if flow=='normal':
            if __package__:from .impact_stationary_map import Frame
            else:from impact_stationary_map import Frame
        elif flow=='transport':
            if __package__:from .impact_stationary_flow import Frame
            else:from impact_stationary_flow import Frame
        else:raise ValueError('unknown atlas flow')
        bundle._check()
        if not (bundle.exterior and bundle.disk and bundle.feedback and bundle.mirror
                and len(bundle.children)==2 and all(c.config.get('thermal') for c in bundle.children)):
            raise ValueError('need both thermal patches, disk, collar and common exterior')
        self.origin=b=bundle
        self.flow=flow
        self.s=b.grid.s
        self.steps=0
        self.frame=frame=Frame(b.grid,self.s)
        incoming=b.exterior.graph(self.s)
        self.graph=sg.freeze(incoming)
        self.topology=sg.topology.connected(self.graph)
        initial=incoming.exchange([a.state[:2] for a in incoming.sites])
        self.fields=[sg.Field(frame,i,a,initial[i],graph=incoming) for i,a in enumerate(incoming.sites)]
        del initial
        self.fields.extend(sg.Field(frame,'central' if c.mesh.tangent else 'outer',c,c.state[:2])
                           for c in b.children)
        self.states=[f.initial for f in self.fields]
        for f in self.fields:del f.initial
        self.patches=[Patch(self,c,i) for i,c in enumerate(b.children)]
        self.children=[matter.from_collision(c) for c in b.children]
        self.memory=[deepcopy(getattr(c.material,'contact_memory',None)) for c in b.children]
        self.parent=WholeRim(self)
        self.rim=tuple(d.copy() for d in (*b.grid.state[2:4],b.grid.ring.heat))
        self.cfg=b.children[0].config
        self.audit=[f.audit for f in self.fields]
        self.verify()

    def verify(self):
        metrics=[f.check(x) for f,x in zip(self.fields,self.states)]
        return dict(min_minus_gss=min(x[0] for x in metrics),min_spatial_det=min(x[1] for x in metrics),
                    topology=self.topology,anchor=self.frame.s0,s=self.s,steps=self.steps)

    def _rhs(self,fields,borrowed,bulk,densities):
        sources=dict(bulk)
        for p,S in zip(self.patches,densities):_add(sources,p.transfer.transmit(S))
        rates,info=[],[]
        for j,f in enumerate(self.fields):
            if j<4:v,d=f.rhs(borrowed[j],sources.get(j))
            else:
                tr=self.patches[j-4].transfer
                incoming=tr.incident(borrowed,self.fields[tr.index])
                v,d=f.rhs(fields[j],densities[j-4],incoming)
            rates.append(v)
            info.append(d)
        return rates,info

    def initial_rates(self):
        fields=self.states
        borrowed=self.graph.exchange(fields[:4])
        r,F,bulk,stats=self.parent.rhs(fields,borrowed,self.rim,self.children)
        stages=[p.stage(self.s,state,u,f) for p,state,u,f in zip(self.patches,self.children,fields[4:],F)]
        densities=[p.stress(a,y) for p,a,y in zip(self.patches,self.children,stages)]
        rates,info=self._rhs(fields,borrowed,bulk,densities)
        maximum=max([stats['rate']]+[d['speed_max']/f.h for f,d in zip(self.fields,info)]+
                    [y.rate for y in stages])
        return maximum,r,F,rates,stages,dict(rim=stats,geometry=info)

    def advance(self,ds,cfl=.1):
        """One synchronized midpoint step. No trial acceptance or clock resets."""
        if not (np.isfinite(ds) and ds>0. and 0.<cfl<.35):raise ValueError('bad step')
        limit,r,F,rates,stages,initial=self.initial_rates()
        dt=min(ds,cfl/limit)
        t=self.s
        if not t<t+.5*dt<t+dt:raise ValueError('unresolved stationary time step')
        mid=[_plus(x,d,.5*dt) for x,d in zip(self.states,rates)]
        half=_plus(self.rim,r,.5*dt)
        del rates
        borrowed=self.graph.exchange(mid[:4])
        new,mem,info,children,densities,moments=[],[],[],[],[],[]
        for j,p in enumerate(self.patches):
            a,h,q,(state,S),pair=p.evolve(t,dt,self.children[j],self.memory[j],
                                           self.states[4+j],stages[j],F[j])
            new.append(a)
            mem.append(h)
            info.append(q)
            children.append(state)
            densities.append(S)
            moments.append(pair)
        del stages
        rate,loads,bulk,stats=self.parent.rhs(mid,borrowed,half,children)
        # The first force was held through the drift. Complete its
        # midpoint integral as a canonical kick, without touching pi.
        for j,(p,f) in enumerate(zip(self.patches,loads)):
            dp=dt*(f-F[j])
            new[j]=new[j]._replace(P=new[j].P+dp)
            info[j]['midpoint_load_correction']=peak(dp)
        rates,checks=self._rhs(mid,borrowed,bulk,densities)
        result=[_plus(x,d,dt) for x,d in zip(self.states,rates)]
        rim=_plus(self.rim,rate,dt)
        del rates,borrowed,densities
        for component in (0,1):
            packets={}
            for j,p in enumerate(self.patches):
                S=moments[j][1-component]
                if component==0:S=S+(.5*dt)*moments[j][0]
                if not S.any():continue
                packets[j+4]=S
                _add(packets,p.transfer.transmit(S))
            for i,S in packets.items():
                ix,d=sg.jump(self.fields[i].G+mid[i][0],S)
                result[i][component][ix]+=d
        waves,packets=self.parent.wave(result,rim,new,dt,self.cfg)
        for i,S in packets.items():
            ix,d=sg.jump(self.fields[i].G+result[i][0],S)
            result[i][1][ix]+=d
        for f,state in zip(self.fields,result):f.check(state)
        self.s=t+dt
        self.steps+=1
        self.states,self.children,self.rim,self.memory=result,new,rim,mem
        return dict(self.verify(),ds=dt,cfl=dt*limit,initial=initial,geometry=checks,
                    material=info,rim=stats,ring_wave=waves)

