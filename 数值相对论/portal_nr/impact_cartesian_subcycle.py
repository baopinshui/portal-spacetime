"""Two fine GH steps per synchronized Cartesian parent step.

States contain U=g-G0 and W=dg/ds-V0.  Patch boundaries interpolate U
with its *full* derivative.  Only the discrepancy in the dynamical
increment since the last common time is sent back to the parent.  This
removes the initial interpolation error, including its linear drift.
"""
from dataclasses import dataclass
import numpy as np

if __package__:
    from . import impact_stationary_grid as sg
else:
    import impact_stationary_grid as sg


@dataclass
class Step:
    fine:tuple
    delta:tuple
    report:dict


def _peak(x):
    return float(max(np.max(x,initial=0.),-np.min(x,initial=0.)))


def _hermite(left,right,V,dt,a):
    """Shared U polynomial and analytic W derivative, relative to V."""
    if a==0.:return left
    if a==1.:return right
    u,w=left
    y,z=right
    drift=dt*(V+w)
    A=(y-u)-drift
    B=dt*(z-w)
    return (u+a*drift+a*a*((3.-2.*a)*A+(a-1.)*B),
            w+(a/dt)*(6.*(1.-a)*A+(3.*a-2.)*B))


def sample(left,right,delta,V,dt,a):
    """Synchronized parent state at fraction a of the coarse interval.

    right is the uncorrected endpoint.  The correction is a cubic with
    zero value and zero derivative at the starting slice.  Sampling a
    sequence of already synchronized endpoint pairs requires delta=None.
    """
    if not 0.<dt<np.inf or not 0.<=a<=1.:raise ValueError('invalid sample time')
    if delta is not None and a!=0.:
        right=tuple(x+d for x,d in zip(right,delta))
    return _hermite(left,right,V,dt,a)


def prolong(patch,parent,*,offset=None):
    """Canonical (U,W) on the local chart, including the two V0 offsets."""
    u,w=parent
    # Apply the linear prolongation separately so each patch only reads
    # its local donor brick. V0+W on an entire outer chart can be large.
    if offset is None:offset=patch.prolong(patch.field.V)-patch.reference()[1]
    return patch.prolong(u),patch.prolong(w)+offset


def _feedback(patch,start,end,left,right,dt):
    # A previously present fine oscillation may have nonzero value and
    # slope at the coarse nodes. Neither is an impulse at this instant.
    rate=start[1]-left[1]
    du=(end[0]-start[0])-(right[0]-left[0])-dt*rate
    dw=(end[1]-start[1])-(right[1]-left[1])
    weight=patch.weight[...,None,None]
    out=[]
    for defect in (du,dw):
        change=patch.restrict(weight*defect,active_only=True)
        # Graph receivers are interpolated ghosts. Only independent
        # parent equations can own an accumulated update.
        if patch.requires_halo:
            change[patch.donor][~patch.field.active[patch.donor]]=0.
        out.append(change)
    return tuple(out),(_peak(du[patch.active]),_peak(dw[patch.active]))


class _Fine:
    """A finite patch has parent data at its edge, no outer radiation BC."""
    def __init__(self,patch,start,end,t0,dt,source):
        self.patch=patch
        self.start,self.end=start,end
        self.t0,self.dt=t0,dt
        self.source=source
        self.ref=patch.reference()
        self.G,self.V,self.T,_=self.ref
        self.active=patch.active
        self.h=patch.h
        field=patch.field
        self.damping=field.damping
        self.gauge_rate=field.gauge_rate
        self.balance=field.balance
        self.L=field.viscosity/self.h
        self.fourth=getattr(field,'fourth',1.)
        self.lap=(sg.StrainLaplacian(self.G) if isinstance(getattr(field,'lap',None),sg.StrainLaplacian)
                  else sg._lap)
        if hasattr(getattr(field,'lap',None),'prepare'):
            frame=sg.StrainLaplacian(self.G) if field.lap.frame is not None else None
            self.lap=type(field.lap)(field.viscosity,frame,face_max=field.lap.face_max)
        self.stencil=np.ones_like(self.active)
        margin=2 if self.L else 1
        edge=self.stencil.copy()
        edge[margin:-margin,margin:-margin,margin:-margin]=False
        if not self.active.any() or (self.active&edge).any():
            raise ValueError('insufficient fine GH stencil halo')
        self.matter=np.nonzero(np.any(self.T!=0.,axis=(-1,-2)))
        g=self.G[self.matter]
        inv=np.linalg.inv(g)
        self.cold=(inv@self.T[self.matter]@inv)*np.sqrt(-np.linalg.det(g))[:,None,None]
        self.stats={}
        self.source_peak=self.event_peak=0.

    def boundary(self,state,a):
        # All arrays are private stage buffers. No interpolation writes
        # into the saved parent data or the input fine state.
        target=_hermite(self.start,self.end,self.V,self.dt,a)
        for buf,q in zip(state,target):buf[~self.active]=q[~self.active]
        return state

    def rhs(self,state,a):
        u,w=self.boundary(state,a)
        G=self.G+u
        V=self.V+w
        dense=self.source(self.t0+a*self.dt) if callable(self.source) else self.source
        T=self.T
        if dense is not None:
            if dense.shape!=G.shape:raise ValueError('wrong fine source shape')
            self.source_peak=max(self.source_peak,_peak(dense[self.active]))
            rho=dense.copy()
            rho[self.matter]+=self.cold
            k=np.nonzero(np.any(rho!=0.,axis=(-1,-2)))
            T=np.zeros_like(G)
            T[k]=sg._covariant(G[k],rho[k])
        acc,stats=sg.bg.gh.rhs(G,V,T,self.h,self.ref,stationary=True,
            active=self.active,balance=self.balance,gauge_rate=self.gauge_rate,damping=self.damping)
        for key,value in stats.items():self.stats[key]=max(self.stats.get(key,0.),float(value))
        if self.L:
            # D(Du) needs Du on one ghost row. Its own stencil reads
            # the second populated halo row, even on an exterior patch.
            first=np.zeros_like(u)
            if hasattr(self.lap,'prepare'):self.lap.prepare(self.G,u,self.stencil)
            self.lap(u,first,self.stencil,False,self.L)
            self.lap(V,acc,self.active,False,2.*self.L)
            if self.fourth:self.lap(first,acc,self.active,False,-self.L*self.fourth)
        V[~self.active]=0.
        acc[~self.active]=0.
        return V,acc

    def step(self,state,a,loads):
        h=.5*self.dt
        x=tuple(q.copy() for q in state)
        k1=self.rhs(x,a)
        mid=tuple(q+.5*h*r for q,r in zip(x,k1))
        k2=self.rhs(mid,a+.25)
        third=tuple(q+.75*h*r for q,r in zip(x,k2))
        k3=self.rhs(third,a+.375)
        result=tuple(q+(h/9.)*(2.*r+3.*s+4.*t) for q,r,s,t in zip(x,k1,k2,k3))
        if loads:
            # Exact two moments of impulses within this subinterval.
            # The full resolved momentum and energy are deposited once.
            impulse=np.zeros_like(x[0])
            moment=np.zeros_like(impulse)
            for lag,S in loads:
                impulse+=S
                moment+=lag*S
                self.event_peak=max(self.event_peak,_peak(S[self.active]))
            G=self.G+mid[0]
            for q,S in zip(result,(moment,impulse)):
                idx,jump=sg.jump(G,S)
                q[idx]+=jump
        return self.boundary(result,a+.5)


def advance(patch,left,right,dt,*,state=None,source=None,events=(),t0=0.):
    """Advance one patch independently, returning its fine state and update.

    left/right are the two ghost-filled parent (U,W) pairs from one
    parent prediction.  state is the preceding fine (U,W) pair or None
    on creation.  source(t) supplies the local densitized contravariant
    stress increment at absolute time t. events contain (tau,S) with
    relative time tau in [0,dt] and integrated stress density S.

    Compute all patches against the same prediction, then add their
    deltas only once before publishing the synchronized endpoint.
    """
    if not (0.<dt<np.inf and t0<t0+.5*dt<t0+dt<np.inf):
        raise ValueError('unresolved Cartesian subcycle')
    offset=patch.prolong(patch.field.V)-patch.reference()[1]
    u0=prolong(patch,left,offset=offset)
    u1=prolong(patch,right,offset=offset)
    start=u0 if state is None else state
    if len(start)!=2 or any(x.shape!=u0[0].shape for x in start):
        raise ValueError('wrong fine state shape')
    loads=([],[])
    for tau,S in events:
        if not 0.<=tau<=dt or S.shape!=u0[0].shape:
            raise ValueError('invalid timed stress on patch')
        j=int(tau>.5*dt)
        loads[j].append(((j+1)*.5*dt-tau,S))
    fine=_Fine(patch,u0,u1,t0,dt,source)
    middle=fine.step(start,0.,loads[0])
    end=fine.step(middle,.5,loads[1])
    clock,volume=sg.topology._metric(fine.G,end[0],patch.active)
    delta,defect=_feedback(patch,start,end,u0,u1,dt)
    report=dict(fine.stats,chart=int(patch.chart),active=int(np.count_nonzero(patch.active)),
        dt=float(dt),substeps=2,cfl=float(.5*dt*fine.stats['speed_max']/patch.h),
        min_minus_gss=float(clock),min_spatial_det=float(volume),
        source_peak=fine.source_peak,event_peak=fine.event_peak,
        metric_defect=defect[0],rate_defect=defect[1],
        metric_correction=_peak(delta[0][patch.donor]),rate_correction=_peak(delta[1][patch.donor]))
    return Step(end,delta,report)
