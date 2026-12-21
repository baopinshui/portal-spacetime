"""Short same-event gravity feedback controls. No production trajectory."""
from pathlib import Path
from tempfile import gettempdir
from contextlib import contextmanager
from uuid import uuid4
from argparse import ArgumentParser
import json
import numpy as np
if __package__:
    from . import impact_bridge_feedback as fb, impact_bridge_coupled as cs
else:
    import impact_bridge_feedback as fb, impact_bridge_coupled as cs


def pulse(n,*,absorbing=True):
    """Plane TT pulse. 1D reduction of Boundary.rhs, explicit midpoint."""
    h=1./n
    x=h*np.arange(n+1)
    z=(x-.28)/.04
    u=np.exp(-z*z)
    v=2.*z*u/.04
    def rhs(g,gt):
        a=np.empty_like(g)
        a[1:-1]=((g[2:]-g[1:-1])+(g[:-2]-g[1:-1]))/h**2
        a[0]=(2./h)*(-gt[0]-(g[0]-g[1])/h)
        a[-1]=(2./h)*(-gt[-1]-(g[-1]-g[-2])/h) if absorbing else 0.
        return a
    count=round(1.12/(.1*h))
    dt=1.12/count
    for step in range(count):
        mid=v+.5*dt*rhs(u,v)
        v=v+dt*rhs(u+.5*dt*v,mid)
        u=u+dt*mid
    return dict(n=n,steps=count,cfl=dt/h,peak=fb._peak(u))


@contextmanager
def _checkpoint(root):
    # Some external Windows volumes cannot create private-mode 0700
    # directories. tempfile then repeatedly tries different names.
    parent=Path(root if root else gettempdir()).resolve()
    parent.mkdir(parents=True,exist_ok=True)
    path=parent/('exchange-'+uuid4().hex)
    path.mkdir()
    folder=path/'bundle'
    try:yield folder
    finally:
        if folder.exists():
            for name in ('manifest.json','collar.npz','disk.npz','child_0.npz','work_child_0.npz'):
                (folder/name).unlink(missing_ok=True)
            folder.rmdir()
        path.rmdir()


def trial(path,*,subcycles=2,output=None):
    """A loaded checkpoint drives the parent, then accepts the incoming jet."""
    c=cs.impact_solver.Collision.load(path)
    if cs.impact_work.Work.path(path).exists():cs.impact_work.Work(c,path)
    c.trace_monitor=True
    center=bool(c.mesh.tangent)
    a=fb.at.Atlas.from_throat(c.pair) if center else fb.at.Atlas(c.pair)
    rim=cs.bg.bridge.Rim(a)
    q=cs.bg.Collar(rim,n=8 if center else 12,nz=16,guard=12 if center else 6,
                   s=fb.volume._clock(rim,c))
    disk=cs.central.Disk(q,layers=7) if center else None
    b=fb.Boundary(c.xyz.shape[:3],c.mesh.dx)
    def edges(c):
        return [fb._peak(x[b.edge]) for x in c.state[:2]]
    def advance(run):
        c=run.children[0]
        before=edges(c)
        n=c.step
        info=run.advance(1.e-5)
        assert c.feedback is None
        values=info['exchange'][0]
        return dict(ds=info['ds'],step=c.step,substeps=c.step-n,
                    before=before,after=edges(c),
                    source=info['left']['disk_source' if center else 'source'],
                    impulses=[x['parent_impulse'] for x in info['native'][0]],
                    min_gap=min(x['gap'] for x in info['native'][0]),
                    peak_speed=max(x['instant_face_speed'] for x in info['native'][0]),
                    **values)
    run=cs.Bundle(q,[c],disk=disk,feedback=True,subcycles=subcycles)
    first=advance(run)
    if any(first[k]<=0. for k in ('source','incident','drive','incoming_end')):
        raise ArithmeticError('missing nonzero round-trip')
    def state(run):
        c=run.children[0]
        return (run.grid.state+(() if run.disk is None else run.disk.state)+c.state+(c.face,)+
                (() if c.work_audit is None else tuple(c.work_audit.arrays().values())))
    with _checkpoint(output) as dest:
        run.save(dest)
        other=cs.Bundle.load(dest)
        for x,y in zip(state(run),state(other)):np.testing.assert_array_equal(x,y)
        second=advance(run)
        clone=advance(other)
        for x,y in zip(state(run),state(other)):np.testing.assert_array_equal(x,y)
        assert second==clone and second['before']==first['after']
    return dict(path=str(path),restart_exact=True,steps=[first,second])


def audit(root,output):
    rows={}
    for name,index in (('exterior15',80),('inertia15',100)):
        path=Path(root)/name/f'checkpoint_{index:08d}.npz'
        rows[name]=trial(path,output=output)
        print(name,json.dumps(rows[name],allow_nan=False),flush=True)
    rows['pulse']=[pulse(n) for n in [128,256,512]]
    rows['fixed']=pulse(256,absorbing=False)
    return rows


if __name__=='__main__':
    arg=ArgumentParser(description=__doc__)
    arg.add_argument('--root',type=Path,default=Path(__file__).resolve().parent/'logs/common/v12')
    arg.add_argument('--temporary',type=Path,default=Path(__file__).resolve().parent/'logs/common/v13')
    arg.add_argument('--output',type=Path)
    options=arg.parse_args()
    result=audit(options.root,options.temporary)
    text=json.dumps(result,indent=2,allow_nan=False)
    if options.output:
        with options.output.open('x',encoding='utf8') as f:f.write(text+'\n')
    print(text)
