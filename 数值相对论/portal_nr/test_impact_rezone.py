"""Independent restart and swept-contact checks on the normal remap."""
from dataclasses import replace,asdict
from pathlib import Path
import json
import numpy as np
import pytest
if __package__:
    from . import impact_rezone as rz, impact_expand, impact_work
    from .impact_throat import Throat
else:
    import impact_rezone as rz, impact_expand, impact_work
    from impact_throat import Throat

root=Path(__file__).resolve().parent/'logs'/'common'


@pytest.mark.parametrize('g',[0.,.12,.45])
def test_widths_and_extension(g):
    m=rz.grid.Mesh(depth=.00015,grading=g,layers=11,normal_scheme='sbp')
    y=rz.split(m,first=5,last=9)
    i=np.arange(6)
    np.testing.assert_array_equal(m.reach(i),y.reach(i))
    assert m.reach(m.layers)==pytest.approx(y.reach(y.layers))
    assert rz.grid.Mesh(**json.loads(json.dumps(asdict(y))))==y
    z=replace(y,layers=y.layers+3)
    np.testing.assert_array_equal(y.widths,z.widths[:y.layers])
    np.testing.assert_array_equal(rz.grid.normal_grid(y)[0],rz.grid.normal_grid(z)[0][:y.layers])
    for i,d in enumerate(z.reach(np.arange(z.layers+1))):
        assert z.index(d)==pytest.approx(i)
        assert d==pytest.approx(z.widths[:i].sum())
    np.testing.assert_allclose(rz._overlap(m,y).sum(axis=0),m.widths,rtol=4.e-14)
    np.testing.assert_allclose(rz._overlap(m,y).sum(axis=1),y.widths,rtol=4.e-14)


@pytest.mark.parametrize('w',[(),(.0003,0.),(.0003,-.2),(.0003,np.nan),(.0002,)])
def test_widths_invalid(w):
    with pytest.raises(ValueError):
        rz.grid.Mesh(depth=.0003,normal_widths=w)


@pytest.mark.parametrize('scheme',['endpoint','sbp','midpoint','biased'])
def test_linear_displacement_profile(scheme):
    original=rz.grid.Mesh(depth=.0002,grading=.15,layers=10,normal_scheme=scheme)
    fine=rz.split(original,first=5,last=8)
    for x,y in ((original,fine),(fine,original)):
        m,n=map(rz.grid.Volume,(rz.solver.Pair(),)*2,(x,y))
        T=rz._overlap(x,y)/y.widths[:,None]
        B,a=rz._displacement(m,n,T,5)
        D=.87*m.nodes+.00043
        transferred=np.r_[D[:5],B@D,D[-1]+a*(D[-1]-D[-2])]
        np.testing.assert_allclose(transferred,.87*n.nodes+.00043,rtol=2.e-14)
    assert rz.target(fine,fine.layers)==fine
    new=rz.target(fine,20)
    assert new.reach(20)==pytest.approx(fine.reach(fine.layers))


@pytest.mark.parametrize('dynamic',[False,True])
def test_cold_refinement_and_journal(tmp_path,dynamic):
    m=rz.grid.Mesh(.003,7,.0003,7,25,.006,0.,.010,True,'sbp',.025,4,
                   np.deg2rad(8.),surface_quadrature=True,normal_inertia=dynamic)
    c=rz.solver.Collision(Throat(),m,t=-.00001,compatible=True,bonds=True,
                          commuting=True,mixed=True,analytic=True)
    w=impact_work.Work(c)
    w.flux[1,2,3]=.032
    w.peak['face_speed']=.8
    held,skip=rz.refine(c,max_bytes=1)
    assert held is c and not skip['accepted'] and 'host' in skip['reason']
    new,report=rz.refine(c)
    assert report['accepted'] and report['cold']
    assert new.mesh.depth==m.depth/2 and new.mesh.layers==m.layers*2
    assert new.mesh.wall_pitch==m.wall_pitch
    np.testing.assert_array_equal(c.material.xface,new.material.xface)
    assert new.t==c.t and new.step==c.step and new.work_audit.c is new
    assert not np.shares_memory(new.work_audit.flux,w.flux)
    assert all(not x.any() for x in (*new.state,new.face))
    initial=rz._measure(new)
    assert not initial['dv'].any() and not initial['face'].any()
    file=tmp_path/'trial.npz'
    new.save(file)
    new.work_audit.save(file)
    resumed=rz.solver.Collision.load(file)
    q=impact_work.Work(resumed,history=file)
    assert q.peak==w.peak
    np.testing.assert_array_equal(q.flux,w.flux)
    assert resumed.mesh==new.mesh


@pytest.mark.parametrize('name,step',[('face_fitted15',97),('face_out',90)])
def test_existing_contact_checkpoint(tmp_path,name,step):
    path=root/name/f'checkpoint_{step:08d}.npz'
    if not path.exists():pytest.skip('archived trial unavailable')
    c=rz.solver.Collision.load(path)
    c.trace_monitor=True
    if impact_work.Work.path(path).exists():impact_work.Work(c,history=path)
    before=tuple(x.copy() for x in (*c.state,c.face))
    new,report=rz.refine(c)
    assert report['accepted'],report
    for x,y in zip(before,(*c.state,c.face)):
        np.testing.assert_array_equal(x,y)
    for i in (0,1,4,5):
        np.testing.assert_array_equal(c.state[i],new.state[i])
    assert report['face_shift']<1.e-16 and report['face_velocity_change']<5.e-13
    assert report['max_relative_energy_error']<2.e-11
    def charge(a):
        return (a.state[3]*a.material.vol[...,None]).sum(axis=-2)
    np.testing.assert_allclose(charge(c),charge(new),atol=5.e-23)
    path=tmp_path/'loaded.npz'
    new.save(path)
    reloaded=rz.solver.Collision.load(path)
    assert reloaded.mesh==new.mesh
    for x,y in zip((*new.state,new.face),(*reloaded.state,reloaded.face)):
        np.testing.assert_array_equal(x,y)
    # A loaded algebraic normal is determined by a fixed contact stencil.
    unchanged,reason=rz.refine(c,first=0)
    assert unchanged is c and not reason['accepted']
    assert 'contact' in reason['reason'] or 'stationary' in reason['reason']


def test_three_component_trace_preserved_on_loaded_remap():
    path=root/'v12'/'inertia30'/'checkpoint_00000100.npz'
    if not path.exists():pytest.skip('archived trial unavailable')
    c=rz.solver.Collision.load(path)
    assert c.mesh.normal_inertia and c.state[-1].shape[-1]==3
    if impact_work.Work.path(path).exists():impact_work.Work(c,history=path)
    new,report=rz.refine(c)
    assert report['accepted'] and report['fixed_layers']>=5,report
    for i in (0,1,4,5,6,7):np.testing.assert_array_equal(new.state[i],c.state[i])
    for i in (2,3):
        np.testing.assert_array_equal(new.state[i][...,0,:],c.state[i][...,0,:])
    np.testing.assert_array_equal(new.face,c.face)
    assert report['local_velocity_change']<.001 and report['density_change']<.001
    assert report['face_shift']==0. and report['face_velocity_change']<1.e-14
    assert report['max_relative_energy_error']<1.e-11
    # A physically different proposal may close total charge but fail
    # the local material check. It must leave the donor untouched.
    held,skip=rz.refine(c,first=3)
    assert held is c and skip['max_relative_energy_error']<1.e-11
    assert not skip['accepted'] and 'transfer budget' in skip['reason']
    held,skip=rz.refine(c,first=0)
    assert held is c and not skip['accepted']


def test_cannot_move_transverse_anchors():
    p=rz.solver.Pair()
    mesh=rz.grid.Mesh()
    c=rz.solver.Collision(p,mesh,mixed=True,compatible=True)
    for other in (replace(mesh,pitch=.005),replace(mesh,depth=.001)):
        with pytest.raises(ValueError):rz.rezone(c,other)


def test_expansion_after_rezone_keeps_work_and_fluxes(tmp_path):
    if __package__:from .impact_continue import extend
    else:from impact_continue import extend
    original=rz.grid.Mesh(.003,7,.0003,7,25,.006,0.,.010,True,'sbp',.025,4,
                          np.deg2rad(8.),surface_quadrature=True,normal_inertia=True)
    m=rz.split(original)
    old=rz.solver.Collision(Throat(),m,t=0.,compatible=True,bonds=True,
                           commuting=True,mixed=True,analytic=True)
    journal=impact_work.Work(old)
    old.trace_monitor=True
    old.state[4][3,5,4,1]=1.e-10
    old.state[5][4,6,5,0]=1.e-8
    old.state[3][0,1,3,4,0,2]=.002
    old.state[7][0,1,3,4,0]=.001
    for i,field in enumerate(journal.arrays().values()):
        if field.ndim==3:field[4,5,4]=i+1.
        else:field[:]=[i+2.,-i]
    journal.peak['normal_rate']=1.e-15
    new,growth=extend(old,.00024)
    assert growth['expanded'] and growth['phase_momentum_change']<1.e-20
    assert new.trace_monitor and new.work_audit.c is new
    assert new.work_audit.peak==journal.peak
    offset=growth['field_shift']
    box=tuple(slice(i,i+n) for i,n in zip(offset,old.xyz.shape))
    for name,field in new.work_audit.arrays().items():
        src=getattr(journal,name)
        assert not np.shares_memory(field,src)
        np.testing.assert_array_equal(field[box] if field.ndim==3 else field,src)
        assert np.count_nonzero(field)==np.count_nonzero(src)
    filename=tmp_path/'grown.npz'
    new.save(filename)
    new.work_audit.save(filename)
    c=rz.solver.Collision.load(filename)
    w=impact_work.Work(c,history=filename)
    for key,value in w.arrays().items():
        np.testing.assert_array_equal(value,getattr(new.work_audit,key))
