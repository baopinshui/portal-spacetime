"""Local regression checks for streamed metric sampling and heat updates."""
from types import SimpleNamespace

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
import pytest

if __package__:
    from . import impact_mesh as mesh, impact_projection as proj
    from . import impact_heat_wave as heat, impact_ring_heat as ring
    from .test_impact_heat_wave import _sample
    from .test_impact_ring_heat import _grid
else:
    import impact_mesh as mesh, impact_projection as proj
    import impact_heat_wave as heat, impact_ring_heat as ring
    from test_impact_heat_wave import _sample
    from test_impact_ring_heat import _grid


def test_partial_first_edge_and_short_opposite_edge():
    # With gamma_xx=4 the left edge has proper length .001 and the
    # right edge .0002. At the middle point the integral weights of
    # the endpoints must be .2 and .5, even at the first mesh edge.
    x = np.zeros((3,3))
    x[:,0] = [-.0005,0.,.0001]
    v = np.zeros_like(x)
    v[1,1] = .5
    G = np.tile(np.diag([-1.,4.,1.,1.]),(3,1,1))
    dt = 9.261781091243188e-6
    length = .0004
    I,budget,edges,*_ = heat._scaled_impulses(
        x,v,G,np.ones(3),np.ones(3),np.ones(3),(3,1,1),12.*dt,True,0.,length)
    # Project (.5,.5) off the weighted offsets (-.0001,.00005)
    # and restore the center weight by zero total momentum.
    b = np.array([.06,-.36,.30])
    gain = -np.expm1(-12.*dt/length)
    expected = -gain*b[:,None]*(b@v)
    assert_allclose(I,expected,atol=1.e-16)
    assert_allclose(budget,gain*.18**2*abs(b)/.72,atol=1.e-16)
    assert_allclose(edges[:,0],np.cumsum(expected,axis=0),atol=1.e-16)


@pytest.mark.parametrize("length",[None,.4,2.5])
def test_heat_batch_cuts_cross_columns(monkeypatch,length):
    rng = np.random.default_rng(155)
    m,state = _sample(lambda x:rng.uniform(-.3,.3,x.shape),skew=True,n=7)
    def run(block):
        monkeypatch.setattr(heat,'_BLOCK',block)
        sent = []
        result,report = heat.wave(m,0.,state,None,None,.01,.25,length=length,
                                  flux=lambda *a:sent.append(a))
        return (*result,*(np.concatenate(x) for x in zip(*sent))),report
    ref,stats = run(2048)
    new,report = run(37)
    for a,b in zip(new,ref):
        assert_array_equal(a,b)
    assert stats == report


@pytest.mark.parametrize("sampler",[mesh.gather,proj.gather])
def test_same_metric_and_jet_across_batches(sampler):
    rng = np.random.default_rng(408)
    shape = (2,3,19,36,3)
    m = SimpleNamespace(pair=mesh.Pair(),mesh=SimpleNamespace(dx=.1),gather=sampler,
                        x=rng.uniform(-.13,.13,shape),v0=rng.uniform(-.15,.15,shape))
    d = rng.uniform(-1.e-4,1.e-4,(2,)+shape)
    U = rng.uniform(-1.e-5,1.e-5,(14,14,14,4,4))
    origin,t = np.full(3,-.7),1.e-4
    G,dG,X,Y = mesh.Volume.metric(m,t,d,U,origin)
    only = mesh.Volume.metric(m,t,d,U,origin,value_only=True)
    assert_array_equal(G,only)
    positions = mesh.Volume.metric(m,t,d,U,origin,value_only=True,positions=True)
    for a,b in zip(positions,(G,X,Y)):
        assert_array_equal(a,b)
    assert_array_equal(X,m.x+t*m.v0)
    assert_array_equal(Y,X+d)
    g,dg = sampler(U,Y.reshape(-1,3),m.mesh.dx,origin)
    g,dg = g.reshape(G.shape),dg.reshape(dG.shape)
    for j,side in enumerate((-1,1)):
        y = m.x[j]+d[:,j]
        a,b = mesh.geom.covariant(m.pair,0.,y,side,spatial_gradient=True)
        c,e = mesh.geom.covariant(m.pair,0.,y+2.*t*m.v0[j],-side,spatial_gradient=True)
        g[:,j] += a+(c-mesh.geom.ETA)
        dg[:,j] += b+e
    assert_array_equal(g,G)
    assert_array_equal(dg,dG)


def test_ring_values_on_displaced_material(monkeypatch):
    grid = _grid(4)
    rng = np.random.default_rng(126)
    u,_,D,_ = grid.state
    D[:] = rng.uniform(-1.e-6,1.e-6,D.shape)
    u[:] = rng.uniform(-1.e-6,1.e-6,u.shape)
    monkeypatch.setattr(heat,'_BLOCK',31)
    m = grid.ring
    _,x,Q,_,g,_ = m.sample_material(u,D)
    _,y,q,_,values = ring._values(m,u,D,None)
    assert_array_equal(x,y)
    assert_array_equal(q,Q)
    assert_array_equal(g,values)
