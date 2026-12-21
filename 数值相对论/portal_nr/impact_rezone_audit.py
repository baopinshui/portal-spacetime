"""Short, fixed-clock remeshing controls. Prints diagnostics, no production writes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
if __package__:
    from . import impact_rezone as rz, impact_work
else:
    import impact_rezone as rz, impact_work


def compare(path,*,start=0,dt=2.e-7,more=2,first=None):
    c=rz.solver.Collision.load(path)
    c.trace_monitor=True
    def work(c):
        if c.work_audit is not None:return c.work_audit.arrays()
        return {}
    if impact_work.Work.path(path).exists():impact_work.Work(c,history=path)
    def step(c,stop):
        info=c.advance(stop,cfl=.14)
        if c.t!=stop:raise ArithmeticError('need a common shorter step')
        return info
    for _ in range(start):step(c,c.t+dt)
    new,report=rz.refine(c,first=first)
    result=dict(path=str(path),report=report)
    if not report['accepted']:return result
    def same(x,y):return np.array_equal(x,y)
    assert all(same(c.state[i],new.state[i]) for i in (0,1,4,5))
    assert all(same(x,y) for x,y in zip(c.metric(),new.metric()))
    assert all(same(work(c)[k],v) for k,v in work(new).items())
    with TemporaryDirectory(prefix='rezone-') as tmp:
        name=Path(tmp)/'slice.npz'
        new.save(name)
        if work(new):new.work_audit.save(name)
        loaded=rz.solver.Collision.load(name)
        loaded.trace_monitor=True
        if work(new):impact_work.Work(loaded,history=name)
        assert all(same(x,y) for x,y in zip((*new.state,new.face),(*loaded.state,loaded.face)))
        assert all(same(work(new)[k],v) for k,v in work(loaded).items())
        assert loaded.step==new.step and loaded.t==new.t
    result.update(field_exact=True,work_exact=True,checkpoint_exact=True,steps=[])
    for _ in range(more):
        stop=c.t+dt
        a,b=step(c,stop),step(loaded,stop)
        p,q=c.report(),loaded.report()
        result['steps'].append(dict(t=stop,oldJ=a['impulse'],newJ=b['impulse'],
            oldEvents=a.get('impact_events'),newEvents=b.get('impact_events'),
            speed=[p['instant_face_speed'],q['instant_face_speed']],
            gap=[p['gap'],q['gap']],metric_error=rz.solver.peak(c.state[0]-loaded.state[0]),
            derivative_error=rz.solver.peak(c.state[1]-loaded.state[1]),
            force_error=rz.solver.peak(np.asarray(p['zforce'])-q['zforce'])))
    return result


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('from_file',type=Path)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--more',type=int,default=2)
    p.add_argument('--dt',type=float,default=2.e-7)
    p.add_argument('--first',type=int)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    result=compare(a.from_file,start=a.start,more=a.more,dt=a.dt,first=a.first)
    text=json.dumps(result,indent=2,allow_nan=False)
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:f.write(text+'\n')
    print(text)
