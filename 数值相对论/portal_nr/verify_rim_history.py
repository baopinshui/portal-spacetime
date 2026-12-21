"""Short comparison from common initial data on a smaller full ring, without output frames."""
import argparse,gc,json
from dataclasses import replace
from pathlib import Path
import numpy as np
if __package__:
    from . import adaptive,ale,control,exterior,production,rim_checks,subcycle
    from .solver import Solver,cp
else:
    import adaptive,ale,control,exterior,production,rim_checks,subcycle
    from solver import Solver,cp


def history(cap,*,n=24,nz=24,dt=.012,epoch=48,epochs=10,late=False):
    c,p=production.profile()
    c=replace(c,sx=n,sy=n,nz=nz,dt=dt,pad=2.1)
    p=replace(p,epoch=epoch)
    old=state=None
    rows=[]
    stop=6.499299873048535 if late else epochs*epoch*dt
    result=dict(cap=cap,n=n,nz=nz,dt=dt,epoch=epoch,trace=rows,target_tau=stop)
    for start in range(0,(epochs+(8 if late else 0))*epoch,epoch):
        q=adaptive.build(c,p,start,old,None if state is None else state['metric'],smart=True,
                         rim_planes=cap,material=None if state is None else state['material'])
        end=control.plan(q,old,state,0,start,start+epoch)
        if end!=start+epoch:raise ValueError('unexpected synchronization change')
        state=adaptive.remap(state,old,q)
        if start:state,q.info['ale_report']=ale.rezone_state(q,state,face_motion=.08)
        s=Solver(c,state,start,mesh=q,cut=True,causal=True,warn_surface=True)
        production.initialize_rim(s,state,old)
        ext=None
        if 'atlas' in q.info:
            ext=exterior.Exterior(s,old.get('atlas'),state.get('exterior'))
        local=subcycle.Subcycle(s,ext)
        for j in range(start,end+1):
            tau=q.info['times'][-1]
            done=abs(tau-stop)<1.e-12
            try:
                local.stage(check=j==end or done)
                s._check('history')
                control.prepare(local,{})
                if j==end or done:break
                if not late and abs(s.dt-dt)>1.e-13:raise ValueError('choose smaller common dt')
                if not local.pending and s.dt>stop-tau:local.change_dt(stop-tau)
                pair=j+2<=end and (ext is None or ext.pair_safe) and tau+2*s.dt<=stop+1.e-13
                q.info['times'].append(tau+s.dt)
                local.evolve(prepared=True,pair=pair)
            except FloatingPointError as exc:
                if not late:raise
                result.update(failure=str(exc),step=s.step,stage_start_tau=tau)
                print('stop',result['failure'],s.step,tau,flush=True)
                return result
        assert not local.pending
        state=s.snapshot()
        old=q.info
        f=state['metric']
        guard=adaptive.guard_peak(f)
        if ext:
            state['exterior'],diagnostic=ext.snapshot(s,False)
            guard=diagnostic['guard_peak']
        row=rim_checks.common(f,s.T.get(),old,stride=1)
        row.update(weighted=rim_checks.weighted(f,s.T.get(),old,padding=2),
                   t=q.info['times'][-1]*q.h,step=j,guard=guard,atlas=bool(ext),
                   min_det=float(s.buf[41].min().get()),peak=float(abs(f[:10]).max()),
                   rim=old.get('rim',{}).get('total'),ale=old.get('ale_report',{}).get('accepted'))
        if row['guard']>p.edge_tol:raise ValueError('outer guard')
        rows.append(row)
        print(cap,j,row['t'],row['rim'],row['constraint_rms'],row['weighted']['all']['constraint_rms'],
              row['constraint_over_source'],row['min_det'],flush=True)
        if done:return result
        del s,local,ext
        cp.get_default_memory_pool().free_all_blocks()
    raise RuntimeError('not enough epochs to reach target')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--cap',type=int,default=12)
    p.add_argument('--n',type=int,choices=(24,32),default=24)
    p.add_argument('--late',action='store_true',help='target the time of full_04 step 1216 with adaptive dt')
    p.add_argument('--control',action=argparse.BooleanOptionalAction,default=True,
                   help='include the transfer-only control case')
    a=p.parse_args()
    if a.output.exists() or a.cap<1:p.error('choose new output and positive cap')
    result=[]
    for cap in ((None,0,a.cap) if a.control else (None,a.cap)):
        gc.collect()
        result.append(history(cap,n=a.n,epoch=2*a.n,dt=.288/a.n,late=a.late))
    with a.output.open('x',encoding='utf8') as out:json.dump(result,out,indent=2,allow_nan=False)


if __name__=='__main__':main()
