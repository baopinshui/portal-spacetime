"""Causal domain growth and nested refinement in the two meridional directions."""
from dataclasses import dataclass,asdict
import math
import numpy as np
if __package__:
    from .solver import Mesh,L
    from . import far_chart,adaptive_io
else:
    from solver import Mesh,L
    import far_chart,adaptive_io


@dataclass(frozen=True)
class Policy:
    epoch:int=64                 # completed steps, absolute schedule
    halo:float=.65               # minimum extent of uniform vacuum
    growth:float=.65             # grading rate per unit radial distance
    factor:float=3.              # largest vacuum step / reference step
    detail:float=1.e-6           # midpoint error indicator, coordinate units
    edge_tol:float=1.e-9         # all g and d_tau g, three outer layers

    def __post_init__(self):
        if (not all(math.isfinite(a) for a in asdict(self).values()) or
                self.epoch<1 or self.halo<0 or self.growth<0 or not 1<=self.factor<=4
                or self.detail<=0 or self.edge_tol<=0):
            raise ValueError('invalid grid policy')

    def horizon(self,step):
        return (step//self.epoch+1)*self.epoch


def box_limit(D):
    # Stop before the azimuthal axis and before the proved Jacobian bound.
    return min(24.5,.69*D)


def handoff_time(q,p):
    """Last planning horizon before covering the vacuum on Cartesian grids.

    _grow measures at a[-3]. Allow two exterior intervals and one
    more for the first node past the requested clearance. The bound is
    geometric, independent of the evolving field or of a requested stop.
    """
    limit=box_limit(q.D)
    cap=6.45
    for side,h in enumerate((q.dx,q.dy)):
        inner=limit-3*p.factor*h
        if inner<=L:raise ValueError('insufficient collar for the vacuum guard')
        cap=min(cap,far_chart.clearances(inner,inner,q.D)[side]-q.c.pad-4*h)
    if cap<=0:raise ValueError('insufficient collar for the vacuum guard')
    return cap


def _grow(ref,h,D,side,target,p):
    # Regenerate an identical prefix, independent of the number of epochs.
    j=0
    gap=h
    a=[float(ref[-1])]
    halo=max(6,math.ceil(p.halo/h))
    while True:
        if j>=halo and far_chart.clearances(a[-3],a[-3],D)[side] > target:
            break
        j+=1
        if j>halo:gap=min(h*p.factor,gap*(1+min(.20,p.growth*h)))
        v=a[-1]+gap
        if v>box_limit(D):raise ValueError('causal guard requires a larger chart')
        a.append(v)
    return np.r_[-np.array(a[:0:-1]),ref,a[1:]]


def _refine(axis,h,n,frame,p):
    # Max over both sides, the other meridian and all azimuths. Insert a
    # complete plane only where the interval can hold two base spacings.
    # Estimate midpoint error from the residual of local linear interpolation.
    step=np.diff(axis)
    candidates=np.flatnonzero((step>=h*(2.-1.e-10)) & (axis[:-1]>L))
    indices=set()
    u=np.moveaxis(frame,n+1,0)
    for i in candidates:
        if i+2>=len(axis):continue
        for k in (i,i+1,len(axis)-2-i,len(axis)-1-i):
            l,r=step[k-1],step[k]
            error=(r*u[k-1]+l*u[k+1])/(r+l)-u[k]
            value=max(abs(error[:10]).max(),.25*abs(error[10:]).max())
            if value*step[i]**2/(4*l*r)>p.detail:
                indices.update((i,len(axis)-2-i))
                break
    return [.5*(axis[k]+axis[k+1]) for k in sorted(indices)]


def build(c,p,step=0,old=None,frame=None,*,through=None,adaptive_time=False,smart=False,
          rim_planes=None,material=None,face_batch=None,volume_jump=None,v8=False,v9=False):
    """Preserve the epoch except when first enabling face or volume refinement.

    rim_planes counts every added transverse plane, including inherited
    ones. face_batch limits the number added at any one synchronized knot.
    """
    v8=v8 or v9
    q=Mesh(c)
    prior=(old or {}).get('rim')
    # Checkpoint metadata carries restart_phase. Within a run q.info has
    # no such key (the archive writes it to a private metadata copy).
    join=v8 and old is not None and 'restart_phase' in old
    if v8:
        if rim_planes is None:
            rim_planes=prior['cap'] if prior and 'core_total' in prior else 60
        if face_batch is None:face_batch=(prior or {}).get('face_batch',8)
        if volume_jump is None:volume_jump=(prior or {}).get('volume_jump',.20)
    previous_batch=(prior or {}).get('face_batch')
    if face_batch is None:face_batch=previous_batch
    previous_jump=(prior or {}).get('volume_jump')
    if volume_jump is None:volume_jump=previous_jump
    if volume_jump is not None and face_batch is None:
        raise ValueError('volume refinement needs v7')
    migrate=(face_batch is not None and previous_batch is None or
             volume_jump is not None and previous_jump is None)
    if migrate and old and old.get('restart_phase')=='dense midpoint':
        raise ValueError('free-face migration requires a synchronized checkpoint')
    if migrate and rim_planes is None:
        rim_planes=(prior or {}).get('cap',24)+face_batch
    if prior:
        if rim_planes is None:rim_planes=prior['cap']
        if rim_planes<sum(prior['total']):raise ValueError('cannot discard existing rim nodes')
    if rim_planes is not None:smart=True
    end=p.horizon(step) if through is None else through
    if join:
        if old['epoch_stop']<step:raise ValueError('checkpoint past its grid epoch')
        # A checkpoint exactly at regrid time must first be emitted on its
        # original mesh. Revisit the pending change at the next sync.
        end=min(end,old['epoch_stop'] if old['epoch_stop']>step else step+2)
    if end<=step:raise ValueError('empty causal planning interval')
    if smart:adaptive_time=True
    if adaptive_time:
        # Within a segment the clock stays uniform. Change it only at a
        # completed step, preserving the exact epoch at this common knot.
        nominal=q.dt
        tau=adaptive_io.time_at(old,step) if old else step*nominal
        if old:
            q.dt=old.get('next_dt',old['spacing'][0]*(.5 if old.get('halve_at')==step else 1.))
        q.info['clock']=dict(step=step,tau=tau,nominal=nominal)
        q.info['spacing'][0]=q.dt
    horizon=adaptive_io.time_at(q.info,end)
    if smart:
        horizon=tau+(end-step)*nominal
        q.info.update(smart_time=True,times=[tau],next_dt=q.dt,
                      predictor='index-space only; physical times in steps.jsonl',
                      exterior_until=horizon,atlas_handoff=handoff_time(q,p))
        if old and 'ale_axes' in old:q.info['ale_axes']=old['ale_axes']
    limit=box_limit(q.D)
    far_chart.validate(limit,limit,q.D)
    xs=[]
    splits=[]
    for n,(ref,h) in enumerate(((q.rx,q.dx),(q.ry,q.dy))):
        prev=np.array(old['axes_xy'][n]) if old else None
        # The extra guard absorbs finite-difference precursors. Its actual
        # amplitude is independently measured, not inferred from the cone.
        target=(min(horizon,q.info['atlas_handoff']) if smart else horizon)+c.pad+4*h
        axis=prev if join else _grow(ref,h,q.D,n,target,p)
        extra=[]
        if old and not join:
            if old['epoch_stop']>step:
                if old['epoch_stop']!=end:raise ValueError('inconsistent restart horizon')
                axis=prev
            else:
                if old['epoch_stop']!=step or frame is None:raise ValueError('missing regrid state')
                extra=_refine(prev,h,n,frame,p)
                axis=np.unique(np.r_[prev,axis,extra])
        xs.append(axis)
        splits.append(len(extra))
    if rim_planes is not None:
        if __package__:from . import rim_select
        else:import rim_select
        # Keep a restart inside an epoch on the same discretization unless
        # enabling a new refinement policy at a synchronized knot.
        keep=join or prior and old['epoch_stop']>step and not migrate
        xs,rim=rim_select.select(q,xs,old,None if keep else frame,
                                None if keep else material,rim_planes,face_batch=face_batch,
                                volume_jump=volume_jump,v8=v8,
                                forecast=(end-step)*q.dt if v9 else None)
        if join:rim['reason']='restart join'
        q.info['rim']=rim
        if face_batch is not None:q.info['adm_transfer']=True
        if any(rim['added']):
            # The first RHS is linear in dt. Measure the new gravity CFL
            # before stepping; control.prepare scales that RHS in place.
            q.rim_proposal=q.dt
            q.dt*=.5
            q.info.update(next_dt=q.dt)
            q.info['spacing'][0]=q.dt
    q.adapt(*xs)
    if adaptive_time:q.info['origin'][0]=tau-step*q.dt
    guard=min(far_chart.clearances(q.x[-3],q.y[-3],q.D))
    if not smart and not guard>horizon:raise ValueError('unprotected grid')
    q.info.update(policy=asdict(p),epoch_stop=end,splits=splits,clearance=guard,
                  certified_static_until=min(horizon,guard),chart_limit=[limit,limit])
    return q


def remap(state,old,q):
    if state is None:return None
    f=state['metric']
    axes=list(map(np.asarray,old['axes_xy']))
    for n,new in enumerate((q.x,q.y)):
        geometry=None
        if q.info.get('adm_transfer') and not np.array_equal(new,axes[n]):
            q.info['adm_prolongation']=True
            geometry=(axes[1-n],q.D)
        f=adaptive_io._insert(f,axes[n],new,n+1,adm_geometry=geometry)
        axes[n]=new
    return dict(state,metric=f)


def guard_peak(frame):
    return float(max(max(abs(frame[:,s]).max(),abs(frame[:,:,s]).max()) for s in (slice(3),slice(-3,None))))
