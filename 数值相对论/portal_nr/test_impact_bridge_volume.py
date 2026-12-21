import numpy as np
import pytest
from pathlib import Path
from numpy.testing import assert_allclose
if __package__:
    from . import impact_bridge_volume as v,impact_bridge_coupled as cs,impact_bridge_grid as b
    from . import impact_solver as model
else:
    import impact_bridge_volume as v,impact_bridge_coupled as cs,impact_bridge_grid as b
    import impact_solver as model


def incoming(disk=False):
    a=b.at.Atlas()
    mesh=model.Mesh(.003,6,.0003,5,16 if disk else 4,.006,0.,.014 if disk else 0.,True,
                    wall=3 if disk else 0,surface_quadrature=True,normal_inertia=True)
    c=model.Collision(a.throat if disk else a.pair,mesh,t=-.00002,compatible=True,bonds=True,
                      commuting=True,mixed=True)
    r=b.bridge.Rim(a)
    q=b.Collar(r,n=8,nz=12,guard=5,s=v._clock(r,c))
    return q,c


@pytest.mark.parametrize('disk',[False,True])
def test_partial_work_and_charge(disk):
    q,c=incoming(disk)
    rng=np.random.default_rng(12)
    c.state[2][:]=2.e-10*rng.normal(size=c.state[2].shape)
    q.state[2][:]=2.e-9*rng.normal(size=q.state[2].shape)
    q.state[3][:]=2.e-9*rng.normal(size=q.state[3].shape)
    c.state[3][:]=2.e-9*rng.normal(size=c.state[3].shape)
    mo=v.Mosaic(q).attach(c)
    d=mo.audit()
    assert 0.<d['coverage']<1.
    assert 0.<d['max_fraction']<1.
    assert d['labels']==np.prod(c.mesh.shape)*(1 if disk else 2)
    assert max(d['momentum_error'],d['displacement_error'])<1.e-23
    p=cs.Partial(mo)
    m=q.ring
    derivative=rng.normal(size=m.ref.dQ.shape)
    f=m.elastic(derivative,mo.remaining)
    work=(derivative*m.gradient(p.mean(q.state[2]))*mo.remaining[...,None,None]).sum()
    lift=mo.lift(np.zeros_like(f),f)
    rhs=(q.state[2]*mo.remaining[...,None]*f).sum()
    for name,part in mo.regions.items():
        rhs+=(lift[name][1]*c.state[2].reshape(-1,3)*part.weights[:,None]).sum()
    assert_allclose(rhs,work,rtol=1.e-12,atol=1.e-21)
    # Coupling is through centroid forces only. The physical metric,
    # all displacements, trace momentum and integrated stress are fixed.
    old=tuple(x.copy() for x in c.state)
    r=cs._kick(c,c.state[3].copy())
    assert r['impulse']>0. and r['charge']>0.
    assert r['row_change_error']<1.e-19
    for k in (0,1,2,5,6,7):np.testing.assert_array_equal(old[k],c.state[k])


@pytest.mark.parametrize('disk',[False,True])
def test_undisturbed_cold_split(disk):
    q,c=incoming(disk)
    r=cs.step(q,[c],1.e-6)
    assert r['native'][0][0]['analytic_incoming']
    assert not any(a.any() for a in q.state+c.state)
    assert q.ring.transfer is None
    for tag in ('left','right'):
        assert r[tag]['source']==0. and r[tag]['children'][0]['impulse']==0.


def test_wrong_clock_and_double_cover():
    q,c=incoming(True)
    ext,out=incoming()
    with pytest.raises(ValueError,match='different common slices'):v.Mosaic(q).attach(out)
    with pytest.raises(ValueError,match='duplicate'):v.Mosaic(q).attach(c).attach(c)
    mo=v.Mosaic(q).attach(c)
    c.step+=1
    with pytest.raises(ValueError,match='advanced'):mo.restrict()


@pytest.mark.parametrize('folder,index',[('exterior15',80),('inertia15',100)])
def test_nonzero_split(folder,index):
    root=Path(__file__).resolve().parent/'logs'/'common'/'v12'
    path=root/folder/f'checkpoint_{index:08d}.npz'
    if not path.is_file():pytest.skip('local validation history unavailable')
    c=model.Collision.load(path)
    a=b.at.Atlas.from_throat(c.pair) if c.mesh.tangent else b.at.Atlas(c.pair)
    r=b.bridge.Rim(a)
    q=b.Collar(r,n=12,nz=16,guard=6,s=v._clock(r,c))
    direct=cs._stress(c)
    c.evaluate()
    np.testing.assert_array_equal(cs._stress(c),direct)
    d=cs.step(q,[c],1.e-5)
    assert c.step>index and q.steps==2 and q.ring.transfer is None
    assert all(x.any() for x in q.state)
    v._same(d['s'],v._clock(r,c))
    for half in ('left','right'):
        report=d[half]['children'][0]
        assert report['impulse']>0. and report['charge']>0.
        assert report['row_change_error']<1.e-18
        if not c.mesh.tangent:assert d[half]['source']>0.
    assert all(x['instant_face_speed']<1. for x in d['native'][0])


def test_dynamic_work_and_bundle_restart(tmp_path):
    path=Path(__file__).resolve().parent/'logs'/'common'/'v12'/'exterior15'/'checkpoint_00000080.npz'
    if not path.is_file() or not cs.impact_work.Work.path(path).is_file():
        pytest.skip('local validation history unavailable')
    c=model.Collision.load(path)
    r=b.bridge.Rim(b.at.Atlas(c.pair))
    q=b.Collar(r,n=12,nz=16,guard=6,s=v._clock(r,c))
    w=cs.impact_work.Work(c,path)
    src=cs.Bundle(q,[c])
    info=src.advance(1.e-5)
    assert w.peak['collar_step_work']>0.
    assert info['native'][0][0]['parent_impulse']>0.
    for half in ('left','right'):
        assert info[half]['children'][0]['work_deposition_error']<1.e-26
    path=tmp_path/'bundle'
    src.save(path)
    dst=cs.Bundle.load(path)
    for run in (src,dst):run.advance(1.e-5)
    d=dst.children[0]
    for X,Y in zip(src.grid.state+c.state,dst.grid.state+d.state):
        np.testing.assert_array_equal(X,Y)
    for name,X in w.arrays().items():
        np.testing.assert_array_equal(X,d.work_audit.arrays()[name])
