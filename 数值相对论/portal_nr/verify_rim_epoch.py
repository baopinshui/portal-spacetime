"""Full 3D, same-clock GPU comparison within one v5 mesh epoch, no archive writes."""
import argparse,gc,json,time
from pathlib import Path
import numpy as np
if __package__:
    from . import adaptive, adaptive_io, control, production, rim_checks, subcycle
    from .solver import Config, Solver, cp
else:
    import adaptive, adaptive_io, control, production, rim_checks, subcycle
    from solver import Config, Solver, cp


def case(first,old,initial,cap,intervals,stride):
    c=Config(**old['config'])
    policy=adaptive.Policy(**old['policy'])
    if (old.get('atlas') or old.get('rim') or not old.get('smart_time')
            or old.get('restart_phase')=='dense midpoint'):
        raise ValueError('select an unrefined v5 checkpoint before Cartesian handoff')
    q=adaptive.build(c,policy,first,old,initial['metric'],smart=True,
                     rim_planes=cap,material=initial['material'])
    start=q.info['clock']['tau']
    target=start+intervals*q.info['clock']['nominal']
    if first+intervals>old['epoch_stop'] or target>q.info['clearance']:
        raise ValueError('requested comparison exceeds certified mesh interval')
    state=adaptive.remap(initial,old,q)
    if np.shares_memory(state['metric'],initial['metric']) and q.info.get('rim') and any(q.info['rim']['added']):
        raise RuntimeError('new knot initialization requires independent storage')
    s=Solver(c,state,first,mesh=q,cut=True,causal=True,warn_surface=True)
    production.initialize_rim(s,state,old)
    local=subcycle.Subcycle(s)
    del state
    result=dict(cap=cap,shape=list(q.shape),rim=q.info.get('rim'),trace=[])
    k=0
    for goal in np.linspace(start,target,5):
        while True:
            tau=q.info['times'][-1]
            due=abs(goal-tau)<1.e-12
            local.stage(check=due)
            s._check('comparison stage')
            d={}
            control.prepare(local,d)
            if due:
                assert not local.pending
                f=s.U.get()
                row=rim_checks.common(f,s.T.get(),q.info,stride)
                row.update(t=tau*q.h,steps=k,guard=adaptive.guard_peak(f),
                           min_det=float(s.buf[41].min().get()),peak=float(abs(f[:10]).max()))
                if row['guard']>policy.edge_tol:raise ValueError('guard failure')
                result['trace'].append(row)
                print(cap,k,row['t'],row['constraint_rms'],row['weak_constraint_rms'],flush=True)
                del f
                if goal==target:return result
                break
            if not local.pending and s.dt>goal-tau:
                local.change_dt(goal-tau)
            pair=2*s.dt<=goal-tau+1.e-13
            q.info['times'].append(tau+s.dt)
            local.evolve(prepared=True,pair=pair)
            k+=1
        # A synchronized, prepared state is shared by adjacent intervals.
        remaining=(target-start)/4
        if s.dt>remaining:local.change_dt(remaining)
        q.info['times'].append(tau+s.dt)
        local.evolve(prepared=True,pair=2*s.dt<=remaining+1.e-13)
        k+=1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkpoint',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--intervals',type=int,default=64)
    p.add_argument('--stride',type=int,default=2)
    p.add_argument('--cap',type=int,default=24)
    a=p.parse_args()
    if a.output.exists() or min(a.stride,a.cap,a.intervals)<=0:p.error('choose new output and positive settings')
    j,info,initial=adaptive_io.load_checkpoint(a.checkpoint)
    print('loaded',j,flush=True)
    result=dict(first=j,intervals=a.intervals,stride=a.stride,cases=[])
    for cap in (None,0,a.cap):
        gc.collect()
        cp.get_default_memory_pool().free_all_blocks()
        begin=time.perf_counter()
        row=case(j,info,initial,cap,a.intervals,a.stride)
        row['wall_s']=time.perf_counter()-begin
        result['cases'].append(row)
    with a.output.open('x',encoding='utf8') as out:
        json.dump(result,out,indent=2,allow_nan=False)


if __name__=='__main__':main()
