"""Fast identities of the coupled integrator. End-to-end checks in verify_stationary.py."""
import numpy as np
import pytest
if __package__:
    from . import impact_stationary_full as full
    from . import impact_stationary_grid as sg
else:
    import impact_stationary_full as full
    import impact_stationary_grid as sg


def test_wave_characteristics_and_ghost_layer():
    n=20
    r=np.random.default_rng(37)
    T=r.normal(size=(4,4))
    T=T+T.T
    z=np.cos(6.*np.pi*np.arange(n)/n)
    U=np.broadcast_to(z[:,None,None]*T,(5,5,n,4,4)).copy()
    mask=np.ones(U.shape[:3],bool)
    a=np.zeros_like(U)
    sg._lap(U,a,mask,True,.75)
    factor=1.5*(np.cos(6.*np.pi/n)-1.)
    assert np.max(abs(a[1:-1,1:-1]-factor*U[1:-1,1:-1]))<2.e-14
    assert not a[0].any()
    a.fill(0.)
    sg._lap(np.ones_like(U),a,mask,True,.75)
    assert not a.any()


def test_smooth_and_impulsive_moments(monkeypatch):
    a={0:np.array([4.]),2:np.array([1.])}
    b={1:np.array([-12.]),2:np.array([3.])}
    c=full._extrapolate(a,b)
    for k in c:
        assert abs(2*a.get(k,0.)+3*b.get(k,0.)+4*c[k]-9*b.get(k,0.))<1.e-13
    J=np.arange(9.).reshape(1,3,3)
    def packets(t):
        return np.array([t]),np.zeros((1,3)),J
    monkeypatch.setattr(full.envelope,'packets',packets)
    delayed=list(full.moments(([.3],[.2]),1.,delay=.45))
    for (_,moment,_),lag in zip(delayed,(1.15,.75)):
        np.testing.assert_allclose(moment[0,1:,1:],lag*.5*(J+J.swapaxes(-1,-2))[0])
    x,y=full.moments(([.3],[.2]),1.)
    for event,lag in ((x,.7),(y,.3)):
        _,M,I=event
        assert np.allclose(M,lag*I)
        assert np.allclose(I[0,1:,1:],.5*(J+J.swapaxes(-1,-2)))
        assert not I[:,0].any()


def test_static_stencil_both_tensors():
    rng=np.random.default_rng(35)
    x,y=rng.normal(size=(2,8,4,4))
    idx=np.array([[7,0,4],[3,5,1]])
    weights=np.array([[.5,0.,.5],[.1,.3,.6]])
    a,b=sg._blend(x,y,idx,weights)
    for value,source in ((a,x),(b,y)):
        np.testing.assert_allclose(value,np.einsum('ik,ikab->iab',weights,source[idx]))


@pytest.mark.parametrize('balanced',[False,True])
def test_static_flat_gh(balanced):
    base=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(6,5,4,4,4)).copy()
    z=np.zeros_like(base)
    a,q=sg.bg.gh.rhs(base,z,z,.05,(base,z,z,z),stationary=True,
                    balance=balanced,gauge_rate=55.,damping=35.)
    assert not a.any() and q['constraint_max']==0. and q['gauge_max']==0.


def test_identical_spatial_second_jet_in_damped_gauge():
    # Changing time derivatives of the gauge source acts only on g_0a.
    rng=np.random.default_rng(28)
    G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(6,5,4,4,4)).copy()
    z=np.zeros_like(G)
    v=rng.normal(size=z.shape)*.005
    v+=v.swapaxes(-1,-2)
    a,_=sg.bg.gh.rhs(G,v,z,.05,(G,v,z,z),stationary=True,gauge_rate=0.)
    b,_=sg.bg.gh.rhs(G,v,z,.05,(G,v,z,z),stationary=True,gauge_rate=55.)
    np.testing.assert_allclose(a[...,1:,1:],b[...,1:,1:],atol=2.e-14)
    assert abs(a-b).max()>1.e-4


def test_observer_constraint_norm_under_spatial_rescaling():
    # Flat ADM chart with constant shift and alpha. Prescribe a
    # frame-normal energy and an independent physical momentum vector.
    for scales in ([1.,1.,1.],[.2,3.,9.]):
        J=np.diag([.88,*scales])
        J[1:,0]=[.14,-.2,.3]
        shape=(5,6,7,4,4)
        G=np.broadcast_to(J.T@np.diag([-1.,1.,1.,1.])@J,shape)
        T=np.zeros((4,4))
        T[0,0]=2.
        T[1:,0]=T[0,1:]=[.3,0.,.4]
        T=np.broadcast_to(J.T@T@J,shape)
        z=np.zeros_like(G)
        _,q=sg.bg.gh.rhs(G,z,T,.1,(G,z,z,z),stationary=True,balance=False)
        for key in ('max','rms'):
            assert q['energy_raw_'+key]==pytest.approx(2.)
            assert q['momentum_raw_'+key]==pytest.approx(.5)

