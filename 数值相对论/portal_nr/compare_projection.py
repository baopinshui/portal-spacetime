"""Compare short projected and free branches of the SAME checkpoint in RAM.

Both branches use the same synchronization barriers. The second branch
ends exactly at the coordinate time of the first. Do not cross a regrid.
"""
import argparse,gc,json
from pathlib import Path
from time import perf_counter
import numpy as np
if __package__:
    from . import production as pr,exterior,projection
else:
    import production as pr,exterior,projection


def branch(start,old,state,end,every,amount,target,reset_gauge=False,*,
           sample_all=False,correct=None):
    begin=perf_counter()
    c,p=pr.Config(**old['config']),pr.Policy(**old['policy'])
    q=pr.build(c,p,start,old,state['metric'],smart=True,rim_planes=old['rim']['cap'],
               material=state['material'])
    limit=pr.control.plan(q,old,state,start,start,q.info['epoch_stop'])
    assert end<=limit and q.info['axes_xy']==old['axes_xy']
    s=pr.Solver(c,state,start,mesh=q,cut=True,causal=True,warn_surface=True)
    ext=exterior.Exterior(s,old['atlas'],state['exterior']) if 'atlas' in old else None
    local=pr.subcycle.Subcycle(s,ext)
    pj=projection.Projector(q,reset_gauge=reset_gauge)
    f=np.empty(s.U.shape)
    rows=[]
    corrections=[]
    for j in range(start,limit+1):
        due=j>start and j%every==0
        if j>start:
            nxt,pair=pr._advance_clock(local,target)
            q.info['times'].append(nxt)
            local.evolve(prepared=True,pair=pair and not due and j<end and (not ext or ext.pair_safe))
        final=q.info['times'][-1]==target if target else j==end
        sample=sample_all or final or due or j==start or every==2
        local.stage(check=sample)
        s._check('test slice')
        if due and amount:
            r=(pj.project(local,f,s.dt,amount=amount) if correct is None
               else correct(pj,local,f,s.dt,amount=amount))
            corrections.append(dict(step=j,**r))
            print('project',j,r['status'],r['before']['norm'],r['after']['norm'],
                  r['max_delta_g'],r['max_delta_v'],r['elapsed_s'],flush=True)
        d={}
        if ext:
            _,outer=ext.snapshot(s,local.pending)
            d['guard_peak']=outer['guard_peak']
        else:
            s.U.get(out=f)
            d['guard_peak']=pr.guard_peak(f)
            assert d['guard_peak']<=p.edge_tol
        pr.control.prepare(local,d,j==start)
        row=dict(step=j,t=q.h*q.info['times'][-1],guard=d['guard_peak'],midpoint=local.pending)
        if sample:
            s.U.get(out=f)
            if due and amount:
                report=r['after']
            else:
                volumes=[f.reshape(20,-1)]
                if ext:
                    if local.pending:
                        for layer in ext.layers:layer.advance(s,ext.H,0.,3)
                        ext.exchange(False)
                    volumes.extend(p.u.get() for p in ext.layers)
                    if local.pending:
                        for layer in ext.layers:layer.advance(s,ext.H,0.,3)
                report=pj._measure(volumes,s.T.get(),False)[0]
                del volumes
            row.update(constraints=report,max_dg=float(np.max(np.abs(f[:10]))),
                       max_v=float(np.max(np.abs(f[10:]))),min_clock_sq=float(s.buf[42].min().get()),
                       min_det_map=float(s.buf[41].min().get()),strain=float(np.sqrt(s.buf[40].max().get())))
            print('knot',amount,j,row['t'],report['norm'],report.get('exterior',{}).get('norm'),row['guard'],flush=True)
        rows.append(row)
        if final:break
    if not final:raise ValueError('requested comparison crosses an epoch')
    return dict(amount=amount,tau=q.info['times'][-1],rows=rows,corrections=corrections,
                elapsed_s=perf_counter()-begin),f,s.M.get()


def compare(path,steps,every,amount,reset_gauge=False):
    start,old,state=pr.load_checkpoint(path)
    assert old['restart_phase']=='synchronized' and steps>0 and every>0 and 0.<amount<=1
    end=start+steps
    result=dict(checkpoint=str(path),start=start,every=every)
    free,f0,m0=branch(start,old,state,end,every,0.,None)
    gc.collect()
    pr.cp.get_default_memory_pool().free_all_blocks()
    projected,f1,m1=branch(start,old,state,end,every,amount,free['tau'],reset_gauge)
    assert projected['tau']==free['tau']
    def difference(x,y):
        return max(float(np.max(abs(a-b))) for a,b in zip(x,y))
    changes=dict(g=difference(f0[:10],f1[:10]),v=difference(f0[10:],f1[10:]),
                 displacement=difference(m0[:3],m1[:3]),velocity=difference(m0[3:],m1[3:]))
    print('terminal differences',changes,flush=True)
    return dict(**result,free=free,projected=projected,terminal_differences=changes)


def compare_cached(path,baseline,every,amount,reset_gauge=False):
    """Reuse the free endpoint for another divisor of the same cadence.

    An even barrier does not change the pairing phase on this all-paired
    branch. Check the initial and final times explicitly.
    """
    data=json.loads(baseline.read_bytes())
    start,old,state=pr.load_checkpoint(path)
    if (Path(data['checkpoint']).resolve()!=path.resolve() or data['start']!=start
            or every<1 or data['every']%every or not 0.<amount<=1.):
        raise ValueError('comparison needs the same checkpoint and a compatible cadence')
    free=data['free']
    end=free['rows'][-1]['step']
    projected,_,_=branch(start,old,state,end,every,amount,free['tau'],reset_gauge)
    assert projected['rows'][0]['t']==free['rows'][0]['t'] and projected['tau']==free['tau']
    return dict(checkpoint=str(path),start=start,every=every,baseline=baseline.name,projected=projected)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('checkpoint',type=Path)
    ap.add_argument('--amount',type=float,default=1.)
    ap.add_argument('--steps',type=int,default=40)
    ap.add_argument('--every',type=int,default=16)
    ap.add_argument('--baseline',type=Path,help='Use a saved free endpoint instead of --steps')
    ap.add_argument('--reset-gauge',action='store_true',help='Compare with also setting C_mu to zero')
    ap.add_argument('--json',type=Path,required=True)
    args=ap.parse_args()
    result=(compare_cached(args.checkpoint,args.baseline,args.every,args.amount,args.reset_gauge)
            if args.baseline else compare(args.checkpoint,args.steps,args.every,args.amount,args.reset_gauge))
    args.json.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
