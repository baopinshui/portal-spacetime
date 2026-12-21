"""Small convergence and conservation checks for fixed-scale wave heating."""
import json
import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
import pytest

if __package__:
    from . import impact_heat_wave as wave, impact_ring_heat as ring
    from .test_impact_heat_wave import _sample, _measure
    from .test_impact_ring_heat import _grid, _energy
else:
    import impact_heat_wave as wave, impact_ring_heat as ring
    from test_impact_heat_wave import _sample, _measure
    from test_impact_ring_heat import _grid, _energy


def _mode(n,L,cycles,stretch=1.):
    """One metre periodic domain, with an arbitrary azimuthal chart scale."""
    x = np.zeros((n,3))
    x[:,2] = np.arange(n)/(n*stretch)
    v = np.zeros_like(x)
    v[:,0] = np.cos(2.*np.pi*cycles*np.arange(n)/n)
    g = np.tile(np.diag([-1.,1.,1.,stretch**2]),(n,1,1))
    rate_dt = .01*L
    I,budget,edge,_,coarse,short,_,limited,_ = wave._scaled_impulses(
        x,v,g,np.ones(3),np.ones(n),np.full(n,float(n)),(1,1,n),rate_dt,True,1./stretch,L)
    assert not short and not limited
    assert_allclose(I,edge[:,2]-np.roll(edge[:,2],1,axis=0),atol=1.e-15)
    assert_allclose((v*I).sum()+budget.sum(),0.,atol=1.e-15)
    gain = -np.expm1(-rate_dt/L)
    return -n*(v*I).sum()/((v*v).sum()*gain),coarse


def test_fixed_wavelength_convergence():
    L,k = .105,3
    exact = (1.-np.sinc(2.*L*k))**2
    losses = []
    for n in (32,64,128,256):
        factor,count = _mode(n,L,k)
        assert count == 0
        assert_allclose(_mode(n,L,k,stretch=2.4)[0],factor,rtol=1.e-12)
        losses.append(abs(factor-exact))
    assert np.all(np.array(losses[:-1])/losses[1:] > 3.)


def test_unresolved_and_resolved_grid_limit():
    for n in (8,16,32,64,128):
        factor,count = _mode(n,1./32,n//2)
        assert_allclose(factor,min(n/32.,1.)**2,atol=1.e-14)
        assert count == (2*n if n<32 else 0)


def test_affine_and_noop():
    def velocity(x):
        return np.cross([.004,-.001,.005],x)+.002*x+[.04,.01,.06]
    m,state = _sample(velocity,skew=True)
    result,report = wave.wave(m,0.,state,None,None,.1,.3,length=2.25)
    for a,b in zip(result,state):
        assert_allclose(a,b,rtol=0.,atol=3.e-14)
    assert report['peak_increment'] < 1.e-28
    assert wave.wave(m,0.,state,None,None,0.,1.,length=2.)[0] is state
    with pytest.raises(ValueError):
        wave.wave(m,0.,state,None,None,.1,.3,length=0.)


@pytest.mark.parametrize('strength',[.1,1.e4])
def test_signed_local_transfer(strength):
    rng = np.random.default_rng(711)
    m,state = _sample(lambda x:rng.uniform(-.4,.4,x.shape),skew=True)
    X = state[0]+m.x
    ids = {tuple(x):i for i,x in enumerate(X.reshape(-1,3))}
    net,energy = np.zeros((len(ids),3)),np.zeros(len(ids))
    def transfer(x,y,J):
        for a,b,j in zip(x,y,J):
            net[ids[tuple(a)]] += j
            net[ids[tuple(b)]] -= j
    def work(x,H):
        for a,h in zip(x,H):
            energy[ids[tuple(a)]] += h
    new,stats = wave.wave(m,0.,state,None,None,.1,strength,length=2.5,
                          transfer=transfer,work=work)
    json.dumps(stats,allow_nan=False)
    assert bool(stats['limited_rows']) == (strength > 1.)
    assert bool(stats['min_multiplier'] < 1.) == (strength > 1.)
    assert stats['truncated_rays'] > 0
    for k in (4,5):
        assert np.all(new[k] >= state[k])
    assert_allclose(net.reshape(X.shape),m.vol[...,None]*(new[1]-state[1]),atol=1.e-14)
    assert_allclose(energy.reshape(X.shape[:-1]),_measure(m,new,nodes=True)-
                    _measure(m,state,nodes=True),atol=1.e-13)
    assert_allclose(_measure(m,new),_measure(m,state),rtol=1.e-12,atol=5.e-11)


def test_periodic_partial_volume():
    g = _grid(12)
    m = g.ring
    p = g.state[3]
    p[0,3,3,0,1] = .45
    V = np.broadcast_to(m.vol,m.heat.shape).copy()
    V[0,3,3,2] = 0.
    initial = _energy(m,m.g0,m.Q0,p)
    L = 2.5*g.dx*g.basis[3,3]
    # The nonlocal stencil is routed along adjacent lifted segments.
    def flux(x,y,J):
        assert np.max(abs(x-y)) < 1.01*g.dx
    stats = ring.wave(g,V,.01,.4,length=L,flux=flux)
    assert stats['active_edges'] > 0
    assert m.heat[0,3,3,-2] > 0.
    assert m.heat[0,3,3,2] == 0.
    assert not m.heat[1].any()
    assert_allclose((V*(_energy(m,m.g0,m.Q0,p)-initial)).sum(),0.,atol=1.e-14)
    assert stats['angular_error'] < 1.e-14


def test_custom_operator_and_default():
    rng = np.random.default_rng(901)
    m,state = _sample(lambda x:rng.uniform(-.3,.3,x.shape),skew=True,n=4)
    args = (m,0.,state,None,None,.01,.3)
    a,sa = wave.wave(*args)
    b,sb = wave.wave(*args,operator=wave._impulses)
    assert sa == sb
    for x,y in zip(a,b):
        assert_array_equal(x,y)
    with pytest.raises(ValueError):
        wave.wave(*args,operator=wave._impulses,length=1.)


@pytest.mark.parametrize('length',[None,2.25])
def test_sparse_second_inversion(monkeypatch,length):
    m,state = _sample(lambda x:np.zeros_like(x),n=8)
    state[1][0,0,4,2,0] = [.89,-.35,.47]
    args = (m,0.,state,None,None,.01,.4)
    calls = []
    original = wave.jit.kinematics
    def counted(g,*args):
        calls.append(len(g))
        return original(g,*args)
    monkeypatch.setattr(wave.jit,'kinematics',counted)
    new,report = wave.wave(*args,length=length)
    assert len(calls)==2 and 0 < calls[1] < calls[0]//2
    def full(G,P,M,B,R,dp,h):
        return original(G,P+dp,M,B,R)[1]
    monkeypatch.setattr(wave,'_new_clock',full)
    ref,stats = wave.wave(*args,length=length)
    for a,b in zip(new,ref):
        assert_array_equal(a,b)
    assert report == stats
