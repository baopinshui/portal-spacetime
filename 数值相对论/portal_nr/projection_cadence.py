"""Compare projection cadence and nonlinear depth on one fixed v6 epoch.

This harness never writes solver states. Every knot, including both sides
of an instantaneous correction and dense midpoints, has a full volume norm.
A pass is an actual nonlinear update including the matter response.
"""
import argparse
import gc
import json
from pathlib import Path
from time import perf_counter
import numpy as np
if __package__:
    from .compare_projection import branch,pr
    from .projection_fields import change
else:
    from compare_projection import branch,pr
    from projection_fields import change


def _state(local):
    volumes=[local.s.U.get().reshape(20,-1)]
    if local.external:
        volumes.extend(layer.u.get() for layer in local.external.layers)
    return volumes


def refine_momentum(pj,local,frame,prior,iterations):
    """Research probe only. Do not publish or retry a failed refinement."""
    if __package__:from .momentum_refine import Momentum
    else:from momentum_refine import Momentum
    tic=perf_counter()
    s,ext=local.s,local.external
    s.U.get(out=frame)
    r,c=pj._residual(0,frame,s.T.get(),False)
    del c
    op=Momentum(s.mesh,frame)
    t0=perf_counter()
    w,history=op.solve(r.reshape(4,*s.mesh.shape),iterations)
    t1=perf_counter()
    op.update(frame,w)
    del r,w,op
    if ext:
        ext.projection_edge(s,0)
        for give in ext.outgoing:give()
        ext.projection_edge(s,1)
    s.U.set(frame)
    if ext:
        ext.exchange()
        ext.projection_edge(s,2)
    local.stage(check=True)
    s._check('research: discrete momentum correction')
    state=_state(local)
    after=pj._measure(state,s.T.get(),False)[0]
    if not after['norm']<prior['norm']:
        raise ArithmeticError(f"momentum correction did not decrease full norm: {prior} -> {after}")
    return dict(before=prior,after=after,status='applied',local_momentum=history,
                iterations=len(history)-1,elapsed_s=perf_counter()-tic,solve_s=t1-t0),state


def repeated(depth,momentum=0):
    """Chain complete projections, not extra sweeps of a frozen operator."""
    if depth<1:raise ValueError('positive depth required')
    def correct(pj,local,frame,dt,*,amount):
        if depth==1 and not momentum:return pj.project(local,frame,dt,amount=amount)
        tic=perf_counter()
        original=_state(local)
        t0=perf_counter()
        trace=[]
        for _ in range(depth):
            report=pj.project(local,frame,dt,amount=amount)
            if trace and not np.isclose(trace[-1]['after']['norm'],report['before']['norm'],
                                        rtol=1.e-12,atol=1.e-14):
                raise ArithmeticError('intermediate projection state mismatch')
            trace.append(report)
            if report['status']!='applied':break
        extra={}
        if momentum and trace[-1]['status']=='applied':
            detail,final=refine_momentum(pj,local,frame,trace[-1]['after'],momentum)
            extra['momentum_refinement']=detail
            after=detail['after']
            elapsed=perf_counter()-t0
        else:
            elapsed=perf_counter()-t0
            final=_state(local)
            after=trace[-1]['after']
        dg,dv,mid,vmax=map(float,np.max([change(x,y,p.sites,dt)
                 for x,y,p in zip(original,final,pj.patches)],axis=0))
        return dict(before=trace[0]['before'],after=after,rounds=trace,**extra,
                    elapsed_s=elapsed,including_comparison_s=perf_counter()-tic,
                    status=trace[-1]['status'],delta_tau=dt,
                    max_delta_g=dg,max_delta_v=dv,prior_max_v=vmax,
                    hermite_midpoint_delta_v=mid,hermite_delta_v_bound=1.5*dg/dt+dv)
    return correct


def _series(data,first=None,last=None):
    rows=data['run']['rows']
    left=rows[0]['step'] if first is None else first
    right=rows[-1]['step'] if last is None else last
    rows=[r for r in rows if left<=r['step']<=right]
    if left>=right or [r['step'] for r in rows]!=list(range(left,right+1)):
        raise ValueError('missing step in the integration interval')
    times=np.array([r['t'] for r in rows])
    dt=np.diff(times)
    if not np.isfinite(times).all() or not (dt>0).all():raise ValueError('invalid clock')
    events={r['step']:r for r in data['run']['corrections'] if left<r['step']<=right}
    after=[r['constraints'] for r in rows]
    before=[events[r['step']]['before'] if r['step'] in events else r['constraints'] for r in rows[1:]]
    return rows,dt,events,after,before


def summarize(data,first=None,last=None):
    rows,dt,events,after,before=_series(data,first,last)
    def metric(path):
        def get(d):
            for k in path.split('.'):d=d[k]
            return d
        # At the right edge of an interval, measure the pre-projection
        # limit. The published-knot convention uses the new state instead.
        a=np.array([get(x) for x in after])
        b=np.array([get(x) for x in before])
        def avg(x):return float(dt@x/dt.sum())
        return dict(mean=avg(.5*(a[:-1]+b)),rms=avg(.5*(a[:-1]**2+b**2))**.5,
                    peak=float(max(a.max(),b.max())),pre_peak=float(b.max()),
                    stored_rms=avg(.5*(a[:-1]**2+a[1:]**2))**.5,
                    stored_peak=float(a.max()),end=float(a[-1]))
    measurements={k:metric(k) for k in ('norm','hamiltonian','momentum','gauge','peak')}
    if 'exterior' in after[0]:measurements['exterior']=metric('exterior.norm')
    passes=[p for e in events.values() for p in e.get('rounds',[e])]
    def increments(k):return [r.get(k,0.) for r in events.values()]
    impulse={k:dict(peak=max(increments(k),default=0.),sum=sum(increments(k)))
             for k in ('max_delta_g','max_delta_v','hermite_midpoint_delta_v')}
    return dict(first=rows[0]['step'],last=rows[-1]['step'],t=[rows[0]['t'],rows[-1]['t']],
        every=data['every'],depth=data['passes'],momentum_iterations=data.get('momentum',0),
        amount=data['run'].get('amount',float(bool(data['every']))),
        events=len(events),attempts=len(passes),
        applied=sum(r['status']=='applied' for r in passes),
        projection_s=sum(increments('elapsed_s')),
        projection_and_extra_copies_s=sum(e.get('including_comparison_s',e['elapsed_s']) for e in events.values()),
        guard_peak=max(r['guard'] for r in rows),impulses=impulse,**measurements)


def compare(items,first=None,last=None):
    first_data=items[0]
    reference=first_data['run']['rows']
    comparison=[]
    for data in items:
        if data['checkpoint']!=first_data['checkpoint']:
            raise ValueError('not the same initial data')
        rows=data['run']['rows']
        if len(rows)!=len(reference) or any((r['step'],r['t'],r['midpoint'])!=
            (s['step'],s['t'],s['midpoint']) for r,s in zip(rows,reference)):
            raise ValueError('different clocks or RK synchronization')
        summary=summarize(data,first,last)
        summary['whole_branch_s']=data['run']['elapsed_s']
        if first_data['every']==0:
            rr=[(r,s) for r,s in zip(rows,reference) if summary['first']<=r['step']<=summary['last']]
            summary['max_abs_change_vs_free']={k:max(abs(r[k]-s[k]) for r,s in rr)
                 for k in ('min_clock_sq','min_det_map','max_dg','max_v','strain')}
            summary['stored_points_below_free']=sum(
                r['constraints']['norm']<s['constraints']['norm'] for r,s in rr[1:])
        comparison.append(summary)
    return comparison


def windows(items,width):
    """Time RMS on every contiguous width-step interval of a checked comparison."""
    compare(items)
    rows=items[0]['run']['rows']
    if not 1<=width<len(rows):raise ValueError('bad window width')
    return [dict(first=a['step'],last=b['step'],
                 rms=[summarize(d,a['step'],b['step'])['norm']['rms'] for d in items])
            for a,b in zip(rows,rows[width:])]


def experiment(path,steps,every,depth,momentum=0,*,amount=1.):
    if steps<1 or every<0 or depth<0 or bool(every)!=bool(depth):
        raise ValueError('use 0x0 for the free run, otherwise a positive cadence and depth')
    if momentum<0 or (momentum and not depth):raise ValueError('invalid momentum budget')
    if not 0.<amount<=1.:raise ValueError('projection relaxation must be in (0, 1]')
    if momentum and amount!=1.:raise ValueError('momentum study assumes full relaxation')
    if every and (every%2 or steps%every):raise ValueError('choose whole periods of even length')
    start,old,state=pr.load_checkpoint(path)
    if old['restart_phase']!='synchronized' or start%2 or steps%2:
        raise ValueError('start and finish on synchronized even steps')
    # Even absolute barriers preserve the pairing phase of this checkpoint.
    # End by step on ALL branches, and check for identical physical clocks.
    run,_,_=branch(start,old,state,start+steps,every or 4,amount if every else 0.,None,
                   sample_all=True,correct=repeated(depth,momentum) if depth else None)
    return dict(checkpoint=str(path),start=start,every=every,passes=depth,momentum=momentum,run=run)


def save(path,data):
    with path.open('x',encoding='utf8') as f:
        f.write(json.dumps(data,indent=2,allow_nan=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint',type=Path)
    parser.add_argument('--steps',type=int,default=48)
    parser.add_argument('--amount',type=float,default=1.,help='Relaxation of each standard pass')
    parser.add_argument('--schedule',nargs='+',default=['0x0','4x1','8x2','16x4'])
    parser.add_argument('--prefix',type=Path,required=True,help='New file prefix for this comparison')
    parser.add_argument('--reference',type=Path,help='Existing free-run JSON for the same experiment')
    args=parser.parse_args()
    results=[json.loads(args.reference.read_bytes())] if args.reference else []
    for key in args.schedule:
        every,depth,*extra=map(int,key.split('x'))
        if len(extra)>1:parser.error('expected period x depth [x momentum iterations]')
        filename=Path(f'{args.prefix}_{key}.json')
        if filename.exists():raise FileExistsError(filename)
        entry=experiment(args.checkpoint,args.steps,every,depth,*extra,amount=args.amount)
        save(filename,entry)
        results.append(entry)
        print('summary',key,json.dumps(compare(results)[-1]),flush=True)
        gc.collect()
        pr.cp.get_default_memory_pool().free_all_blocks()
    save(Path(f'{args.prefix}_summary.json'),compare(results))
