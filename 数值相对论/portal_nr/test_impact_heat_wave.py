"""Independent Hamiltonian, flux, and mode tests of interior wave heating."""
import json
from types import SimpleNamespace

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
import pytest

if __package__:
    from . import impact_material as mat, impact_heat_wave as waves
    from . import impact_elastic_trial as trial, impact_elastic_sequence as seq
else:
    import impact_material as mat, impact_heat_wave as waves
    import impact_elastic_trial as trial, impact_elastic_sequence as seq


def _sample(velocity, *, skew=False, normal=1., n=9):
    """Two independent material phases on a synthetic two-sided volume."""
    shape = (2,2,n,5,5)
    surface = shape[:-1]
    m = SimpleNamespace(mesh=SimpleNamespace(shape=shape,surface=surface))
    m.sgn = np.array([1.,-1.])[:,None,None,None,None]
    m.vol = np.ones(shape[1:])
    side,i,j,k = np.indices(shape[1:])
    m.x = np.stack([i.astype(float),j+20.*side,(k+1.)*normal],axis=-1)
    m.xface = m.x[...,0,:].copy()
    m.xface[...,2] -= .75*normal
    m.v0 = np.zeros_like(m.x)
    m.p0 = np.zeros(shape+(3,))
    m.vround = np.zeros_like(m.p0)
    m.w = np.ones(shape[1:])
    m.c = np.zeros(m.x.shape)
    m.q0 = np.broadcast_to(np.eye(3),shape+(3,3)).copy()
    D = np.zeros_like(m.p0)
    D[1,...,0] = 2.*n
    slip = np.zeros(surface+(3,))
    heat = np.zeros(shape)
    face_heat = np.zeros(surface)
    g = np.broadcast_to(np.diag([-1.,1.,1.,1.]),shape+(4,4)).copy()
    if skew:
        rng = np.random.default_rng(402)
        g[...,1,1] = 1.3
        g[...,0,1] = g[...,1,0] = -.04
        g[...,2,3] = g[...,3,2] = .12
        g[...,0,0] -= .2*rng.random(shape)
        m.vol *= 1.+rng.random(m.vol.shape)
        m.w *= .5+rng.random(m.w.shape)
        m.c += .3*rng.normal(size=m.c.shape)
        m.q0[...,1,0] = .12
        D += .04*rng.normal(size=D.shape)
        slip += .02*rng.normal(size=slip.shape)
        heat += rng.random(shape)
        face_heat += rng.random(surface)
    m.metric = lambda *args,**kwargs:g
    m.gradient = lambda *args:0.
    x = m.x+D
    A = m.xface+D[...,0,:]+slip
    x[...,0,:] += (x[...,0,:]-A)/3.
    va,v = velocity(A),velocity(x)
    P = mat.evaluate(g,m.q0,v,m.w,m.c,m.sgn,heat=heat).p
    PA = mat.evaluate(g[...,0,:,:],m.q0[...,0,:,:],va,m.w[...,0],
                      m.c[...,0,:],m.sgn[...,0],heat=face_heat).p
    pi = (PA-P[...,0,:])*.25
    P[...,0,:] += pi
    return m,(D,P,slip,pi,heat,face_heat)


def _measure(m,state,*,nodes=False):
    """Recover signed total H, P and L per branch directly from the action."""
    D,dP,slip,pi,heat,face_heat = state
    g = m.metric()
    q = m.q0
    X = m.x+D
    A = m.xface+D[...,0,:]+slip
    X[...,0,:] += (X[...,0,:]-A)/3.
    PB = m.p0+dP
    PA = PB[...,0,:]+3.*pi
    PB[...,0,:] -= pi
    V = m.vol.copy()
    V[...,0] *= .75
    def totals(x,p,g,q,w,c,sig,V,heat):
        v = mat.velocity(g,q,p,w,c,sig,heat=heat)
        a = mat.evaluate(g,q,v,w,c,sig,heat=heat)
        h = mat._dot(p,v)-a.L
        data = np.concatenate((h[...,None],p,np.cross(x,p)),axis=-1)
        return data*V[...,None]
    B = totals(X,PB,g,q,m.w,m.c,m.sgn,V,heat)
    B[...,0,:] += totals(A,PA,g[...,0,:,:],q[...,0,:,:],m.w[...,0],m.c[...,0,:],
                        m.sgn[...,0],m.vol[...,0]*.25,face_heat)
    return B[...,0] if nodes else B.reshape(2,2,-1,7).sum(axis=2)


def test_incident():
    m = trial.mesh.Volume(trial.Throat(),seq.grid(.0003,first_fraction=.5))
    m.gather = trial._incoming
    state = trial.law.seed(m,True)
    for t in (-.0002,0.):
        result,report = waves.wave(m,t,state,np.zeros(3),None,.00001,2.)
        for a,b in zip(result,state):
            assert_array_equal(a,b)
        assert report['heat_added'] == [0.,0.]


def test_affine():
    def affine(x):
        return np.cross([.004,-.001,.005],x)+.002*x+[.04,.01,.06]
    m,state = _sample(affine,skew=True)
    result,report = waves.wave(m,0.,state,None,None,1.,2.)
    for a,b in zip(result,state):
        assert_allclose(a,b,rtol=0.,atol=3.e-14)
    assert report['peak_increment'] < 1.e-28


@pytest.mark.parametrize("strength",[.01,1.,1.e5])
def test_conservation_and_flux(strength):
    rng = np.random.default_rng(122)
    m,state = _sample(lambda x:rng.uniform(-.4,.4,x.shape),skew=True)
    initial = _measure(m,state)
    D = state[0]
    ids = {tuple(x):i for i,x in enumerate((m.x+D).reshape(-1,3))}
    net = np.zeros((len(ids),3))
    raised = np.zeros_like(net)
    energy = np.zeros(len(ids))
    gamma = m.metric()[...,1:,1:].reshape(-1,3,3)
    records = []
    def transfer(x,y,J):
        records.append(len(x))
        for a,b,p in zip(x,y,J):
            net[ids[tuple(a)]] += p
            net[ids[tuple(b)]] -= p
    def flux(x,y,J):
        for a,b,p in zip(x,y,J):
            impulse = gamma[ids[tuple(a)]] @ p
            raised[ids[tuple(a)]] += impulse
            raised[ids[tuple(b)]] -= impulse
    def work(x,change):
        for a,delta in zip(x,change):
            energy[ids[tuple(a)]] += delta
    updated,report = waves.wave(m,0.,state,None,None,.15,strength,
                                transfer=transfer,flux=flux,work=work)
    json.dumps(report,allow_nan=False)
    assert sum(records) == report['active_edges'] > 0
    assert_allclose(net.reshape(D.shape),m.vol[...,None]*(updated[1]-state[1]),
                    rtol=5.e-13,atol=8.e-15)
    assert_allclose(raised,net,rtol=5.e-13,atol=8.e-15)
    assert_allclose(energy.reshape(D.shape[:-1]),_measure(m,updated,nodes=True)
                    -_measure(m,state,nodes=True),rtol=1.e-12,atol=1.e-13)
    assert_allclose(_measure(m,updated),initial,rtol=1.e-12,atol=3.e-11)
    for i in (4,5):
        assert np.all(updated[i] >= state[i])
    assert min(report['heat_added']) > 0.
    assert report['energy_error'] < 2.e-11
    assert report['momentum_error'] < 2.e-12
    assert report['angular_error'] < 2.e-10
    assert updated[0] is state[0] and updated[2] is state[2]


@pytest.mark.parametrize("component",[0,1])
def test_selectivity(component):
    def run(k):
        def motion(x):
            return .2*np.cos(k*np.pi*x[...,:1])*np.eye(3)[component]
        m,state = _sample(motion,n=33)
        initial = state[1]
        result,report = waves.wave(m,0.,state,None,None,.25,1.)
        assert report['damped_points'] > 0
        return np.sum((initial-result[1])*initial)/np.sum(initial**2)
    short,long = run(1.),run(1./16.)
    assert short > .1
    assert 0. < long < short/1000.


def test_strong_boost_compressed_normal():
    rng = np.random.default_rng(402)
    def motion(x):
        v = rng.normal(size=x.shape)
        return .99995*v/np.linalg.norm(v,axis=-1,keepdims=True)
    m,state = _sample(motion,normal=1.e-9)
    initial = _measure(m,state)
    for _ in range(3):
        state,report = waves.wave(m,0.,state,None,None,.5,2.)
        assert report['peak_increment'] > 0.
    assert_allclose(_measure(m,state),initial,rtol=2.e-10,atol=2.e-7)


def test_tiny_shear_at_high_boost():
    def velocity(x):
        bulk = np.array([.3,.6,.7])
        bulk *= .999993/np.linalg.norm(bulk)
        return bulk+1.e-9*np.cos(np.pi*x[...,:1])*[2.,-1.,0.]
    m,state = _sample(velocity)
    new,report = waves.wave(m,0.,state,None,None,.1,1.)
    assert 0. < report['peak_increment'] < 1.e-10
    assert np.all(new[4] >= 0.)


def test_zero_and_invalid():
    m,state = _sample(lambda x:0.*x)
    unchanged,report = waves.wave(m,0.,state,None,None,1.,0.)
    assert unchanged is state and not report['damped_points']
    with pytest.raises(ValueError):
        waves.wave(m,0.,state,None,None,1.,-.1)
    state[4].flat[0] = -.1
    with pytest.raises(ValueError):
        waves.wave(m,0.,state,None,None,1.,1.)
