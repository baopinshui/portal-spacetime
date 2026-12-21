"""Small CPU tests of fixed-spacing chart expansion and exact restarts."""
from dataclasses import replace
import json
import numpy as np
import pytest

if __package__:
    from . import impact_expand as ex
else:
    import impact_expand as ex

solver=ex.solver
SMALL=solver.Mesh(pitch=.0045,positive=3,negative=2,layers=4,depth=.0015,dx=.004)


def _bits(a,b):
    np.testing.assert_array_equal(a.view(np.uint64),b.view(np.uint64))


def _embedding(old,new):
    h=old.mesh.dx
    offset=np.rint((old.origin-new.origin)/h).astype(int)
    field=tuple(slice(k,k+n) for k,n in zip(offset,old.xyz.shape[:3]))
    shift=new.mesh.negative-old.mesh.negative
    _,_,M,N,K=old.mesh.shape
    face=(slice(None),slice(None),slice(M),slice(shift,shift+N))
    body=face+(slice(K),)
    _bits(new.xyz[field],old.xyz)
    _bits(new.material.x[body[1:]],old.material.x)
    _bits(new.material.xface[face[1:]],old.material.xface)
    _bits(new.material.q0[body[1:]],old.material.q0)
    _bits(new.material.p0[body],old.material.p0)
    assert new.t==old.t and new.step==old.step
    assert old.pair==new.pair
    assert (new.mesh.dx,new.mesh.pitch,new.mesh.depth)==(h,old.mesh.pitch,old.mesh.depth)
    assert len(old.state)==len(new.state)
    for key in ('conservative','compatible','bonds'):
        assert old.config.get(key)==new.config.get(key)
    for i,(a,b) in enumerate(zip((*old.state,old.face),(*new.state,new.face))):
        index=face if i==len(old.state) else body if i in (2,3) else field
        _bits(a,b[index])
        assert not np.shares_memory(a,b)
        assert np.count_nonzero(a)==np.count_nonzero(b)
    assert new.background is None and new.flow is None


def test_multiple_grows_and_restart(tmp_path):
    old=solver.Collision(mesh=SMALL,t=-.0002,compatible=True,bonds=True)
    assert ex.grow(old,0.) is old
    old.t=.00003
    old.step=11
    rng=np.random.default_rng(489)
    for field in (*old.state,old.face):
        field[:]=rng.normal(size=field.shape)*1.e-12
    prior=[a.copy() for a in (*old.state,old.face)]
    mid=ex.grow(old,.0008)
    new=ex.grow(mid,.0035)
    assert new.mesh.negative>old.mesh.negative
    assert new.mesh.positive>old.mesh.positive and new.mesh.layers>old.mesh.layers
    for a,b in ((old,mid),(mid,new),(old,new)):
        _embedding(a,b)
    for a,b in zip(prior,(*old.state,old.face)):
        _bits(a,b)
    assert ex.grow(new,.0035) is new
    path=tmp_path/'grown.npz'
    new.save(path)
    loaded=solver.Collision.load(path)
    _embedding(old,loaded)
    _bits(loaded.xyz,new.xyz)
    for a,b in zip((*new.state,new.face),(*loaded.state,loaded.face)):
        _bits(a,b)
    report=ex.enclosure.certificate(loaded,.0035)
    json.dumps(report,allow_nan=False)
    assert report['valid'] and loaded.config==new.config
    print('nested grid shapes',old.xyz.shape[:3],mid.xyz.shape[:3],new.xyz.shape[:3])


@pytest.mark.parametrize('conservative',[False,True])
def test_cold_precontact_and_exact_carrier(conservative):
    old=solver.Collision(mesh=SMALL,t=-.0004,conservative=conservative)
    before=ex.enclosure.certificate(old,-.0001)
    assert before['valid'] and not before['front_active']
    assert ex.grow(old,-.0001) is old
    new=ex.grow(old,.0011)
    _embedding(old,new)
    assert all(np.count_nonzero(a)==0 for a in (*new.state,new.face))
    x,y=old.metric()
    a,b=new.metric()
    shift=np.array(new.config['grid_offset'])
    take=tuple(slice(i,i+n) for i,n in zip(shift,old.xyz.shape[:3]))
    _bits(x,a[take])
    _bits(y,b[take])
    assert ex.enclosure.certificate(new,.0011)['valid']
    with pytest.raises(ValueError,match='backwards'):
        ex.grow(new,new.t-.0001)


def test_minimal_time_plan_and_early_budget(monkeypatch):
    pair=solver.Pair()
    t=.0035
    mesh=ex.plan(pair,SMALL,t)
    info=ex.estimate(pair,SMALL,t,t_start=-.0004)
    json.dumps(info,allow_nan=False)
    assert (mesh.positive,mesh.negative,mesh.layers)==tuple(info[k] for k in ('positive','negative','layers'))
    assert solver.bound(pair,mesh)>=t
    for key in ('positive','layers'):
        assert solver.bound(pair,replace(mesh,**{key:getattr(mesh,key)-1}))<t
    reduced=replace(mesh,negative=mesh.negative-1)
    # The quarter-cell stagger leaves less than one untouched negative
    # layer even in the flat limit with unit transverse propagation speed.
    assert (reduced.negative-1.25)*mesh.pitch<t
    assert info['host_bytes']>info['device_bytes']>0
    with pytest.raises(MemoryError):
        ex.plan(pair,SMALL,t,max_device_bytes=1024)
    def forbidden(*args):
        pytest.fail('oversized request allocated a surface coordinate table')
    monkeypatch.setattr(ex,'_footprint',forbidden)
    with pytest.raises(MemoryError):
        ex.plan(pair,SMALL,t,max_bytes=1)
    with pytest.raises(MemoryError):
        ex.plan(pair,replace(SMALL,pitch=1.e-9),t)
