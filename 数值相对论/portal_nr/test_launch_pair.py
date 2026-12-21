"""CPU-only launch checks. Do not start an integration or a CUDA kernel."""
from dataclasses import replace
import json
import sys
import numpy as np
import pytest

if __package__:
    from . import launch_pair as launch
else:
    import launch_pair as launch


PAIR=launch.solver.Pair()
MESH=launch.solver.Mesh(pitch=.003,layers=10,positive=10,negative=5,depth=.0003,dx=.005)
START,END=-.00015,.0006


def forbidden(*args,**kwargs):
    pytest.fail('launched an allocation or GPU call before preflight')


def test_default_preserves_previous_axes_and_config():
    mesh,origin,shape,estimate=launch._layout(PAIR,MESH,START,END)
    assert mesh==MESH and shape==(27,18,11)
    assert estimate['host_bytes']==105298888 and estimate['device_bytes']==9066816
    c=launch.make(PAIR,MESH,START,END)
    before=launch.solver.Collision(PAIR,MESH,t=START,compatible=True,bonds=True,commuting=True)
    assert c.config==before.config and c.t==before.t and c.step==before.step
    np.testing.assert_array_equal(origin,before.origin)
    np.testing.assert_array_equal(c.xyz,before.xyz)
    np.testing.assert_array_equal(c.material.x,before.material.x)
    assert launch.impact_enclosure.certificate(c,END)['valid']
    print('default shape, origin, CPU and GPU bytes',shape,origin,
          estimate['host_bytes'],estimate['device_bytes'])


def test_memory_fallback_keeps_necessary_halos():
    # The original run has more than one dispensable extra layer. Only
    # the compact certified extent fits this deliberately narrow budget.
    c=launch.make(PAIR,MESH,START,END,max_device_bytes=8000000)
    assert c.xyz.shape[:3]==(25,16,11)
    assert launch.impact_enclosure.certificate(c,END)['valid']
    assert c.mesh==MESH


def test_side_wall_growth_reaches_the_launched_grid():
    if __package__:from .impact_throat import Throat
    else:from impact_throat import Throat
    p=Throat.from_pair(PAIR)
    m=launch.solver.Mesh(.003,7,.0001,4,8,.006,0.,.010,True,'sbp',.025,2,
                         np.deg2rad(8.),wall_spacing=.0001,surface_quadrature=True)
    start,end=-.00003,.00012
    plan=launch.impact_expand.plan(p,m,end,t_start=start)
    assert plan.wall>m.wall
    c=launch.make(p,m,start,end,mixed=True,analytic=True)
    assert c.mesh==plan
    assert launch.impact_enclosure.certificate(c,end)['valid']


def test_reject_before_volume_or_grid_allocation(monkeypatch):
    monkeypatch.setattr(launch.solver,'Collision',forbidden)
    with pytest.raises(MemoryError):
        launch.make(PAIR,MESH,START,END,max_bytes=1024)
    with pytest.raises(MemoryError):
        launch.make(PAIR,MESH,START,END,max_device_bytes=1024)
    with pytest.raises(MemoryError):
        launch.make(PAIR,replace(MESH,dx=1.e-10),START,END)
    with pytest.raises((ValueError,MemoryError)):
        launch.make(PAIR,MESH,-200.,END)
    with pytest.raises(ValueError):
        launch.make(PAIR,MESH,.001,.002)


def test_header_checks_precede_restart_load(tmp_path,monkeypatch):
    p=tmp_path/'state.npz'
    c=launch.make(PAIR,MESH,START,END)
    c.save(p)
    initial=launch._checkpoint_layout(p,END)
    assert initial['field_cells']==np.prod(c.xyz.shape[:3])
    monkeypatch.setattr(launch.solver.Collision,'load',forbidden)
    with pytest.raises(MemoryError):
        launch._restart(p,END,max_device_bytes=512)
    with pytest.raises(MemoryError):
        launch._restart(p,END,max_bytes=512)
    with pytest.raises(ValueError):
        launch._restart(p,START,advance=True)
    with pytest.raises(ValueError):
        launch._restart(p,START-.0001)
    with np.load(p,allow_pickle=False) as z:
        data={k:z[k] for k in z.files}
    # The rest of the archive is well formed but an array header disagrees.
    altered=tmp_path/'wrong_shape.npz'
    np.savez(altered,**dict(data,ut=data['ut'][:-1]))
    with pytest.raises(ValueError,match='inconsistent checkpoint field ut'):
        launch._restart(altered,END)
    manifest=json.loads(data['manifest'].tobytes())
    manifest['config']['shape'][0]=2**30
    data['manifest']=np.frombuffer(json.dumps(manifest).encode(),np.uint8)
    altered=tmp_path/'oversized.npz'
    np.savez(altered,**data)
    with pytest.raises(MemoryError):
        launch._restart(altered,END)


def test_restart_preserves_clock_and_grows(tmp_path):
    c=launch.make(PAIR,MESH,START,END)
    c.t=.00001
    c.step=7
    c.state[4][12,9,4,0]=3.e-9
    path=tmp_path/'checkpoint.npz'
    c.save(path)
    same=launch._restart(path,END)
    assert same.config==c.config and same.t==c.t and same.step==7
    np.testing.assert_array_equal(c.state[4],same.state[4])
    newer=launch._restart(path,.001)
    assert newer.t==c.t and newer.step==7
    assert newer.mesh.positive>c.mesh.positive
    assert launch.impact_enclosure.certificate(newer,.001)['valid']
    assert np.count_nonzero(newer.state[4])==1


@pytest.mark.parametrize('options',[
    ['--until','nan'],['--initial','inf'],['--initial','.0001'],
    ['--until','-.1'],['--pitch','nan'],['--depth','0'],['--dx','inf'],
    ['--layers','3'],['--dt-max','0'],['--dt-max','nan'],
    ['--cfl','1'],['--cfl','nan'],['--every','0'],
])
def test_bad_arguments_before_device_access(options,monkeypatch):
    monkeypatch.setattr(launch,'_device_budget',forbidden)
    monkeypatch.setattr(sys,'argv',['launch_pair.py',*options])
    with pytest.raises(SystemExit) as error:
        launch.main()
    assert error.value.code==2


def test_cli_plan_only_and_clock_resolution(tmp_path,monkeypatch,capsys):
    monkeypatch.setattr(launch,'_device_budget',lambda:10_000_000)
    monkeypatch.setattr(launch.solver.Collision,'report',lambda c:dict(t=c.t,step=c.step))
    monkeypatch.setattr(launch,'integrate',forbidden)
    monkeypatch.setattr(launch.pair_trial,'approach',forbidden)
    monkeypatch.setattr(sys,'argv',['launch_pair.py'])
    launch.main()
    data=json.loads(capsys.readouterr().out)
    assert data['coverage']['valid'] and data['config']['shape']==[27,18,11]
    assert data['initial']==dict(t=START,step=0)
    folder=tmp_path/'must_not_exist'
    monkeypatch.setattr(sys,'argv',['launch_pair.py','--short',str(folder),'--dt-max','1e-300'])
    with pytest.raises(SystemExit) as error:
        launch.main()
    assert error.value.code==2 and not folder.exists()


def test_central_dynamic_plan(monkeypatch,capsys):
    monkeypatch.setattr(launch,'_device_budget',lambda:500_000_000)
    monkeypatch.setattr(launch.solver.Collision,'report',lambda c:dict(t=c.t,step=c.step))
    monkeypatch.setattr(launch,'integrate',forbidden)
    monkeypatch.setattr(sys,'argv',['launch_pair.py','--throat','--until','.00018'])
    launch.main()
    data=json.loads(capsys.readouterr().out)
    m=launch.solver.Mesh(**data['config']['mesh'])
    p=launch.solver.impact_io.pair_from(data['config'])
    assert m.normal_inertia and m.wave_halo and m.normal_scheme=='sbp'
    assert m.wall>=9 and m.layers>=13 and data['coverage']['valid']
    assert launch.impact_expand.wave_buffer(p,m,.00018)==m
    bigger=launch.impact_expand.wave_buffer(p,m,.0006)
    assert bigger.wall>m.wall and bigger.layers>m.layers
    assert bigger.widths[0]==m.widths[0] and bigger.wall_pitch==m.wall_pitch
