"""Reproducible short checks of the coupled stationary grid.

The geometry check freezes the source. Its time is not physical collision
progress. The translation check only changes a label in a disposable copy.
"""
import argparse
import json
from pathlib import Path
import numpy as np

if __package__:
    from . import impact_stationary_full as full,impact_stationary_rays as rays,launch_stationary as io
else:
    import impact_stationary_full as full,impact_stationary_rays as rays,launch_stationary as io


def geometry(run,until,limit,out):
    """Stress all active metric equations, including the radiation boundary."""
    out.mkdir(parents=True,exist_ok=False)
    io._write(out/'geometry.json',dict(fixed_source=True,config=run.config,until=until,limit=limit))
    with (out/'geometry.jsonl').open('x',encoding='utf8') as stream:
        for i in range(limit):
            x=run.states
            k1,ini=run._rates(run.graph.exchange(x),{})
            rate=max(q['speed_max']/f.h for f,q in zip(run.fields,ini))
            dt=min(.28/rate,.005,until-run.s)
            half=full._combine(x,k1,.5*dt)
            k2,info=run._rates(run.graph.exchange(half),{})
            third=full._combine(x,k2,.75*dt)
            k3,end=run._rates(run.graph.exchange(third),{})
            run.states=full.rk3(x,k1,k2,k3,dt)
            run.s+=dt
            run.steps+=1
            row=run.verify()
            row.update(ds=dt,max_constraint=max(q['constraint_max'] for q in ini+info+end),
                       max_gauge=max(q['gauge_max'] for q in ini+info+end))
            stream.write(json.dumps(row,allow_nan=False)+'\n')
            stream.flush()
            if run.s>=until:break
    print('metric only',run.s,run.steps,flush=True)


def compare(a,b):
    p,q=dict(io._arrays(a)),dict(io._arrays(b))
    assert p.keys()==q.keys()
    return {k:float(np.max(abs(u-q[k]))) for k,u in p.items()}


def handoff(run,out,ds):
    """Record two frames, reload, compare a continuation and a clock translation."""
    points={0:[.015,.015,.015],1:[.012,.003,.006],2:[.012,.003,.006],3:[2.7,2.5,.06],
            'outer':[.00031,np.sqrt(3.)+.00021,.00019],'central':[.0002,.00025,.00019]}
    history={f.chart:rays.History(run,f.chart) for f in run.fields}
    def record(obj,row):
        for h in history.values():h.capture(obj)
    io.launch(run,run.s+4*ds,ds,.15,2,out,observer=record)
    checks={str(k):h.audit(np.array(points[k])) for k,h in history.items()}
    io._write(out/'rays.json',checks)
    b=io.load(out/'state_000000002')
    assert b.s==run.s and b.memory==run.memory
    resumed={k:rays.History(b,k) for k in history} if getattr(run,'whole',False) else {}
    run.advance(ds,cfl=.15)
    b.advance(ds,cfl=.15)
    knots={}
    for k,h in resumed.items():
        h.capture(b)
        history[k].capture(run)
        left=history[k].sample(h.t[0],np.asarray(points[k]),interval=0)
        right=h.sample(h.t[0],np.asarray(points[k]),interval=0)
        # The shared restart instant is at the right end of the old interval.
        knots[k]=max(float(np.max(abs(a-b))) for a,b in zip(left,right))
        assert knots[k]==0.
    diff=compare(run,b)
    assert max(diff.values())==0. and b.memory==run.memory
    row=dict(restart=diff,ray_knots=knots)
    if getattr(run,'whole',False):
        b.s+=.45
        run.advance(ds,cfl=.15)
        b.advance(ds,cfl=.15)
        row['shifted_clock_only']=compare(run,b)
        assert max(row['shifted_clock_only'].values())<1.e-10
    io._write(out/'comparison.json',row)
    print(json.dumps(row),flush=True)


def refinement(path,out,blocks=2,regrid=2,ds=.003,cfl=.24):
    """Fork one saved state for a three-step comparison and one restart.

    Common endpoints are mandatory. Never compare to a nearby step.
    """
    if __package__:
        from . import impact_cartesian as cart,review_stationary as review
    else:
        import impact_cartesian as cart,review_stationary as review
    from time import monotonic
    run=io.load(path)
    if not getattr(run,'whole',False) or run.amr is not None:
        raise ValueError('need an unrefined whole-rim step')
    if min(blocks,regrid)<1 or run.steps%regrid:
        raise ValueError('start the comparison at a regridding step')
    run.config.update(blocks=blocks,regrid=regrid)
    run.amr=cart.Hierarchy(run,blocks,regrid)
    first=run.steps
    histories={i:rays.History(run,i) for i in (0,1,3)}
    points={0:np.array([-.0375,-.3375,.45]),1:np.array([.012,.003,.006]),
            3:np.array([2.7,2.5,.06])}
    jumps={}
    def observe(r,row):
        for k,h in histories.items():
            h.capture(r)
            if len(h.t)<3:continue
            left,right=(h.sample(h.t[1],points[k],interval=i) for i in (0,1))
            jumps[k]=max(jumps.get(k,0.),*(float(np.max(abs(x-y))) for x,y in zip(left,right)))
    io.launch(run,run.s+4*ds,ds,cfl,3,out,checkpoint=2,observer=observe)
    fine=review.records(out)
    if not all(q.get('refinement') for q in fine):raise AssertionError('missing refinement')
    other=io.load(out/f'state_{first+2:09d}')
    other.advance(ds,cfl)
    diff=compare(run,other)
    if other.s!=run.s or other.memory!=run.memory or max(diff.values())!=0.:
        raise AssertionError('restart disagrees with continuous adaptive evolution')
    del other
    control=io.load(path)
    rows=[]
    for row in fine:
        t=monotonic()
        q=control.advance(row['ds'],cfl)
        q['seconds']=monotonic()-t
        rows.append(q)
    delta=review.compare(fine,rows)
    result=dict(source=str(path),restart=diff,control=rows,dt=run.s-control.s,
                diff={k:float(np.max(abs(x-y))) for k,x,y in zip(('X','P','heat'),run.rim,control.rim)},
                comparison=delta,ray_knots=jumps)
    io._write(out/'control.json',result)
    print(json.dumps(dict(comparison=delta,ray_knots=jumps,restart_max=max(diff.values()))),flush=True)
    if max(jumps.values())>0.:raise AssertionError('discontinuous ray knots')


def archive(paths):
    """Check sparse exact endpoints at fixed probes with physical null data."""
    points={0:[-.0375,-.3375,.45],1:[.012,.003,.006],2:[.012,.003,.006],3:[-1.188,-1.881,.198]}
    peak=np.zeros(4)
    largest=np.zeros(4)
    history=[]
    for group in rays.from_checkpoints(paths):
        if len(group[0].t)<3:continue
        t=group[0].t[-2]
        history.append(float(t))
        for k,h in group.items():
            x=np.array(points[k])
            a,da=h.sample(t,x,interval=0)
            b,db=h.sample(t,x,interval=1)
            inv=rays.audit._inverse(a)
            tangent=-inv[:,0]/np.sqrt(-inv[0,0])+np.eye(4)[3]/np.sqrt(a[3,3])
            state=np.r_[x,a@tangent,0.]
            f,w,_=rays.audit._rhs(h,t,state,0)
            g,v,_=rays.audit._rhs(h,t,state,1)
            peak=np.maximum(peak,[abs(a-b).max(),abs(da-db).max(),abs(f-g).max(),abs(w-v)])
            q,r,s,z=h._endpoints(1,x)[:,0]
            largest[k]=max(largest[k],abs(s-q-.5*(h.t[-1]-t)*(r+z)).max())
            h.sample(.5*(t+h.t[-1]),x)
    if not history:raise ValueError('need at least three checkpoints')
    row=dict(knots=history,probes=points,jumps=dict(zip(('metric','derivative','rhs','frequency'),peak)),
             max_increment_defect=largest.tolist())
    if peak.max()>0.:raise AssertionError('sparse ray time jump')
    return row


def cadence(run,out,ds):
    """Hold out odd frames of a four-step run to check s interpolation."""
    from copy import copy
    probes={0:[-.0375,-.3375,.45],1:[.012,.003,.006],2:[.012,.003,.006],3:[-1.188,-1.881,.198]}
    histories={k:rays.History(run,k,max_frames=5) for k in probes}
    def observe(obj,row):
        for h in histories.values():h.capture(obj)
    io.launch(run,run.s+5*ds,ds,.29,4,out,checkpoint=1,observer=observe)
    report={}
    for k,h in histories.items():
        x=np.asarray(probes[k])
        result=report[k]=dict(times=h.t.tolist())
        for stride in (2,4):
            sparse=copy(h)
            sparse._frames=h._frames[::stride]
            sparse.t=h.t[::stride]
            defects=[]
            for t in h.t[stride//2::stride]:
                g,dg=h.sample(t,x)
                inv=rays.audit._inverse(g)
                tangent=-inv[:,0]/np.sqrt(-inv[0,0])+np.eye(4)[3]/np.sqrt(g[3,3])
                state=np.r_[x,g@tangent,0.]
                a,wa,_=rays.audit._rhs(h,t,state)
                b,wb,_=rays.audit._rhs(sparse,t,state)
                q,dq=sparse.sample(t,x)
                defects.append([abs(q-g).max(),abs(dq-dg).max(),abs(b-a).max(),abs(wb/wa-1.)])
            result[stride]=dict(zip(('metric','derivative','rhs','relative_frequency'),
                                    np.max(defects,axis=0)))
    io._write(out/'cadence.json',report)
    print(json.dumps(report),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['handoff','geometry','refinement','archive','cadence'])
    p.add_argument('output',type=Path)
    p.add_argument('--incoming',type=Path,help='v16 joint handoff')
    p.add_argument('--start',type=Path,help='unrefined whole-rim synchronized checkpoint')
    p.add_argument('--blocks',type=int,default=2)
    p.add_argument('--regrid',type=int,default=2)
    p.add_argument('--ds',type=float,default=.003)
    p.add_argument('--resolution',default=8,type=int)
    p.add_argument('--azimuth',default=24,type=int)
    p.add_argument('--until',type=float,default=.45)
    p.add_argument('--limit',type=int,default=140)
    a=p.parse_args()
    if a.output.exists():p.error('new directory required')
    if a.mode=='cadence':
        if not a.start or a.incoming:p.error('use --start with a whole-rim checkpoint')
        return cadence(io.load(a.start),a.output,a.ds)
    if a.mode=='archive':
        if not a.start or a.incoming:p.error('use --start with a whole run directory')
        row=archive(sorted(x.parent for x in a.start.glob('state_*/manifest.json')))
        io._write(a.output,row)
        print(json.dumps(row),flush=True)
        return
    if a.mode=='refinement':
        if not a.start or a.incoming:p.error('use --start for the comparison')
        return refinement(a.start,a.output,a.blocks,a.regrid,a.ds)
    if a.start:p.error('--start applies to refinement only')
    if a.incoming and a.mode!='handoff':p.error('geometry uses the whole rim')
    run=io.load(a.incoming) if a.incoming else full.Full(resolution=a.resolution,azimuth=a.azimuth)
    if a.mode=='geometry':geometry(run,a.until,a.limit,a.output)
    else:handoff(run,a.output,1.e-6 if a.incoming else .0012)


if __name__=='__main__':main()

