"""Actual nonzero impact packets. No long evolution needed."""
from pathlib import Path
import numpy as np
from numpy.testing import assert_allclose
import pytest
if __package__:
    from . import impact_atlas_transfer as at, impact_solver as solver
else:
    import impact_atlas_transfer as at, impact_solver as solver


LOG=Path(__file__).resolve().parent/'logs'/'common'


def _roundtrip(c):
    a=at.Atlas()
    cache=c.background,c.flow
    saved=[x.copy() for x in (*c.state,c.face)]
    original=at.capture(c,a)
    banks=at.send(original,a)
    central=at.readback(banks,a)
    assert cache[0] is c.background and cache[1] is c.flow
    for src,dst in zip(saved,(*c.state,c.face)):
        np.testing.assert_array_equal(src,dst)
    if c.config.get('bonds'):
        c.evaluate()
        for i,name in enumerate(('T','delta_T')):
            source=c.last_source[i].reshape(-1,4,4)
            np.testing.assert_array_equal(getattr(original.field,name),source)
    assert len(central.matter.index)==np.prod(c.mesh.shape)
    np.testing.assert_array_equal(central.matter.labels,original.matter.labels)
    assert np.max(abs(central.matter.D))>0.
    assert np.max(abs(central.field.u))>0.
    assert np.max(abs(central.field.delta_T))>0.
    for host,part in banks.items():
        assert len(part.field.index)>0 and len(part.matter.index)>0
        assert np.ptp(part.matter.event[:,0])>0.
        assert np.max(abs(part.matter.D))>0.
        assert np.max(abs(part.field.u))>0.
        assert np.max(abs(part.field.delta_T))>0.
        assert np.all(original.matter.event[part.matter.index,3]*host<=0.)
        # Independently invert the delivered canonical momenta and
        # recompute stress from the receiver action for every stream.
        b,m=part.streams,part.matter
        j=np.searchsorted(m.index,b.label)
        g=m.g[j]
        v=at.mat.velocity(g,b.Q,b.P,m.w[j],m.coeff[j],m.labels[j,0])
        assert_allclose(v,b.v,atol=2e-14)
        assert_allclose(at._stress(g,b.Q,v,m,j,a.pair.h),b.T,atol=2e-11,rtol=1.e-12)
        with pytest.raises(ValueError,match='different time'):
            part.moments()
    for key in ('u','du','delta_T'):
        x,y=getattr(original.field,key),getattr(central.field,key)
        assert np.max(abs(x-y))<5.e-14*np.max(abs(x))
    for key in ('g','dg','T','event'):
        assert_allclose(getattr(central.field,key),getattr(original.field,key),
                        rtol=2e-13,atol=1e-12)
    for key in ('D','event','g','v0'):
        assert_allclose(getattr(central.matter,key),getattr(original.matter,key),atol=1.e-14)
    for key in ('Q','v','P','T'):
        assert_allclose(getattr(central.streams,key),getattr(original.streams,key),
                        atol=2.e-12,rtol=2.e-12)
    P,pi=central.moments()
    assert_allclose(P.reshape(c.material.p0.shape),c.material.p0+c.state[3],atol=1.e-12)
    if c.config.get('mixed'):
        assert np.max(abs(c.state[-1]))>0.
        assert_allclose(pi.reshape(c.state[2].shape[:-1]+(2,))[...,0,:],c.state[-1],atol=1.e-13)
        assert len(central.streams.index)==np.prod(c.mesh.shape)+np.prod(c.mesh.surface)
    return central


@pytest.mark.parametrize('name',['central_final/checkpoint_00000011.npz',
                                 'central_half/checkpoint_00000021.npz',
                                 'mix_lift/checkpoint_00000010.npz'])
def test_live_checkpoint(name):
    filename=LOG/name
    if not filename.exists():
        pytest.skip('retained short-run checkpoint unavailable')
    c=solver.Collision.load(filename)
    state=_roundtrip(c)
    print(name,c.t,len(state.matter.index),np.max(abs(state.field.u)),
          np.max(abs(state.field.delta_T)))


@pytest.mark.parametrize('wall',[0,3])
@pytest.mark.parametrize('endpoint',[False,True])
def test_two_real_mixed_steps(tmp_path,wall,endpoint):
    a=at.Atlas()
    mesh=solver.Mesh(pitch=.003,tangent=.014,negative=16,positive=5,layers=6,
                     depth=.0003,dx=.006,integrate_weight=True,wall=wall,surface_quadrature=endpoint)
    c=solver.Collision(a.throat,mesh,mixed=True,conservative=True,bonds=True)
    for t in (.000015,.00003):
        c.advance(t,dt_max=.000015)
    name=tmp_path/'mixed.npz'
    c.save(name)
    try:
        c=solver.Collision.load(name)
    finally:
        name.unlink()
    original=_roundtrip(c)
    assert c.mesh.surface_quadrature is endpoint
    assert original.jump_factor==(.75 if endpoint else 1.)
    # Duplicating a label must not be accepted as an extra quadrature.
    original.matter.labels[0]=original.matter.labels[1]
    with pytest.raises(ValueError,match='duplicate physical'):
        at.send(original,a)
