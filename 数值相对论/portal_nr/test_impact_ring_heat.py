"""Thermal collar checks, including the angular seam and moving time cut."""
import json
from types import SimpleNamespace

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
import pytest

if __package__:
    from . import impact_bridge_grid as bg, impact_ring_heat as ring
    from . import impact_bridge_exterior as ex, impact_bridge_slicing as sl
else:
    import impact_bridge_grid as bg, impact_ring_heat as ring
    import impact_bridge_exterior as ex, impact_bridge_slicing as sl


def _grid(z):
    g = bg.Collar(n=6,nz=z,guard=4)
    g.ring.heat = np.zeros(g.state[2].shape[:-1])
    return g


def _energy(m,G,Q,dP):
    args = m.w,m.coeff,m.sign
    p = m.p0+dP
    v = bg.mat.velocity(G,Q,p,*args,heat=m.heat)
    a = bg.mat.evaluate(G,Q,v,*args,heat=m.heat)
    return bg.mat._dot(v,p)-a.L


def test_save_load_and_gravity(tmp_path):
    g = _grid(4)
    m = g.ring
    a = m.evaluate(g.state[0],*g.state[2:])
    for data in a[:3]:
        assert not data.any()
    m.heat[0,2,1,3] = .1
    b = m.evaluate(g.state[0],*g.state[2:])
    assert b[0].any()
    path = tmp_path/'warm.npz'
    g.save(path)
    clone = bg.Collar.load(path)
    assert_array_equal(m.heat,clone.ring.heat)
    c = clone.ring.evaluate(clone.state[0],*clone.state[2:])
    for a1,b1 in zip(b[:3],c[:3]):
        assert_array_equal(a1,b1)
    m.heat = None
    path = tmp_path/'cold.npz'
    g.save(path)
    with np.load(path,allow_pickle=False) as f:
        assert 'heat' not in f
    assert bg.Collar.load(path).ring.heat is None


@pytest.mark.parametrize('z',[1,2,7])
def test_periodic_covariance(z):
    g = _grid(z)
    p = g.state[3]
    m = g.ring
    V = m.vol
    report = ring.wave(g,V,.001,.25)
    assert report['peak_heat'] == 0. and not p.any()
    p[0,3,3,0,1] = .3
    initial = p.copy()
    report = ring.wave(g,V,.001,.25)
    assert report['heat_added'][0] > 0. and report['heat_added'][1] == 0.
    assert m.heat[0,3,3,-1] > 0.
    result,heat = p.copy(),m.heat.copy()
    p[:] = np.roll(initial,1,axis=3)
    m.heat.fill(0.)
    ring.wave(g,V,.001,.25)
    assert_allclose(np.roll(p,-1,axis=3),result,rtol=1.e-12,atol=2.e-15)
    assert_allclose(np.roll(m.heat,-1,axis=3),heat,rtol=1.e-12,atol=2.e-17)


def test_uncovered_sites_and_seam_flux():
    g = _grid(8)
    m = g.ring
    D,P = g.state[2:]
    rng = np.random.default_rng(508)
    D[:] = rng.normal(size=D.shape)*1.e-4
    P[:] = rng.normal(size=P.shape)*.4
    m.heat[:] = rng.random(m.heat.shape)
    frac = rng.uniform(.1,1.,m.heat.shape)
    frac[:,3,2:4,2:5] = 0.
    V = m.vol*frac
    m.transfer = SimpleNamespace(mean=lambda d:frac[...,None]*d)
    _,x,Q,_,G,_ = m.sample_material(g.state[0],D)
    cold = P.copy(),m.heat.copy(),_energy(m,G,Q,P)
    def key(point):
        return tuple(np.round(point,10))
    ids = {key(y):i for i,y in enumerate(x.reshape(-1,3))}
    gamma = G.reshape(-1,4,4)[:,1:,1:]
    net = np.zeros((len(ids),3))
    energy = np.zeros(len(ids))
    seam = []
    def work(x,change):
        for y,amount in zip(x,change):
            energy[ids[key(y)]] += amount
    def flux(x,y,F):
        assert np.max(abs(x-y)) < 1.02*g.dx
        seam.append((y[:,2]>=m.length).any())
        y[:,2] %= m.length
        for a,b,f in zip(x,y,F):
            i,j = ids[key(a)],ids[key(b)]
            J = gamma[i]@f
            net[i] += J
            net[j] -= J
    report = ring.wave(g,V,.01,4.,flux=flux,work=work)
    json.dumps(report,allow_nan=False)
    assert any(seam)
    assert report['angular_error'] < 1.e-13
    assert report['momentum_error'] < 1.e-13
    assert_array_equal(P[V==0.],cold[0][V==0.])
    assert_array_equal(m.heat[V==0.],cold[1][V==0.])
    assert np.all(m.heat>=cold[1])
    assert_allclose(net.reshape(P.shape),V[...,None]*(P-cold[0]),atol=1.e-14)
    assert_allclose(energy.reshape(V.shape),V*(_energy(m,G,Q,P)-cold[2]),atol=1.e-14)
    assert_allclose(energy.reshape(2,-1).sum(axis=1),0.,atol=1.e-14)
    assert_allclose(report['heat_added'],(V*(m.heat-cold[1])).reshape(2,-1).sum(axis=1))


def test_exterior_clock_reference():
    r = bg.bridge.Rim(slicing=sl.Slicing(sl.at.Atlas(core=.042,shoulder=.060)))
    g = bg.Collar(r,n=10,nz=48,guard=14,s=0.)
    d = ex.central.Disk(g,layers=9)
    e = ex.Exterior(g,d)
    graph = e.graph(g.s)
    assert graph.clock.mask.any()
    D,P = g.state[2:]
    g.ring.heat = np.zeros(D.shape[:-1])
    V = g.ring.vol
    report = ring.wave(g,V,.001,.25,graph=graph)
    assert not P.any() and report['peak_heat'] == 0.
    P[0,graph.clock.mask,1] = .2
    m = graph.clock.reference(g.ring)
    H = _energy(m,m.g0,m.Q0,P)
    report = ring.wave(g,V,.001,.25,graph=graph)
    assert report['heat_added'][0] > 0.
    assert not P[1].any()
    delta = V*(_energy(m,m.g0,m.Q0,P)-H)
    assert_allclose(delta.reshape(2,-1).sum(axis=1),0.,atol=1.e-13)
    for i,t in enumerate(graph.sites):
        t.state[0][...,1,1] = 1.e-6*(i+1)
    pairs = tuple(t.state[:2] for t in graph.sites)
    U = graph.gather(graph.exchange(pairs)[0][0],pairs,D)
    expected = g.ring.sample_material(U,D,graph.clock)[4]
    assert_array_equal(ring._sample(g,graph,d)[4],expected)
