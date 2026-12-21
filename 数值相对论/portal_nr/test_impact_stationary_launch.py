"""Operator changes and asynchronous immutable output."""
from types import SimpleNamespace as NS
import json
import numpy as np
import pytest

if __package__:
    from . import launch_stationary as io,impact_stationary_full as full
    from . import impact_stationary_grid as sg
    from .impact_stationary_viscosity import FaceOperator
else:
    import launch_stationary as io,impact_stationary_full as full
    import impact_stationary_grid as sg
    from impact_stationary_viscosity import FaceOperator


def test_unmodified_knot_and_operator():
    run=full.Full.__new__(full.Full)
    G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(5,6,9,4,4)).copy()
    run.config=dict(face_start=.7,collar_start=.862,local_faces=False,collar_faces=False)
    run.fields=[NS(lap=sg._lap,viscosity=1.05) for i in range(4)]
    run.fields[0].lap=sg.StrainLaplacian(G)
    for t,want in [(.699,[]),(.7,[3]),(.861,[3]),(.863,[0,3])]:
        run.s=t
        run.select_operators()
        assert [i for i,f in enumerate(run.fields) if isinstance(f.lap,FaceOperator)]==want
    lap=run.fields[0].lap
    run.select_operators()
    assert run.fields[0].lap is lap and isinstance(lap.frame,sg.StrainLaplacian)
    run.config['exterior_max_start']=.969
    run.select_operators()
    assert not run.fields[3].lap.face_max
    run.s=.969
    run.select_operators()
    assert run.fields[3].lap.face_max and not lap.face_max
    run.config.update(exterior_fourth_start=.970,exterior_fourth=2.)
    run.s=.970
    run.select_operators()
    assert run.fields[3].fourth==2.
    W=np.zeros_like(G)
    live=np.ones(G.shape[:3],bool)
    W[:,:,0,2,2]=.1
    lap.prepare(G,W,live)
    target=np.zeros_like(G)
    lap(W,target,live,True,1.05)
    assert target[1,1,-1,2,2]>0.
    assert abs(target.sum())<1.e-13
    assert not target[:,:,2:-1].any()


def test_backpressure_and_snapshot_lifetime(tmp_path):
    (tmp_path/'anchor').mkdir()
    (tmp_path/'anchor/manifest.json').write_text('{}')
    a=np.arange(3.)
    run=NS(steps=10,states=[(a,a)],rim=(a,a,a),children=[],memory=[{'j':7}],
           s=.1,flow='transport',frame=NS(s0=0.))
    with io._Writer() as w:
        w.submit(run,tmp_path)
        run.memory[0]['j']=12
        a[0]=14.
        run.steps+=1
        w.submit(run,tmp_path)
    for i,z,k in [(10,0.,7),(11,14.,12)]:
        d=tmp_path/f'state_{i:09d}'
        with np.load(d/'fields.npz') as q:assert q['w0'][0]==z
        assert json.loads((d/'manifest.json').read_text())['memory'][0]['j']==k
    with pytest.raises(FileExistsError):
        with io._Writer() as w:w.submit(run,tmp_path)

