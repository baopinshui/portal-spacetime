"""Check the actual discrete derivative and data ownership of v9 remapping."""
import numpy as np
import pytest

import projection_residual as pr
import rim_fit
import rim_prolong
import geometry


def sample(stationary=False):
    rng = np.random.default_rng(60210)
    x,y = (np.sort(np.r_[np.arange(-5,6)*h,[-.5*h,.5*h]]) for h in (.18,.22))
    f = dict(D=10.,axes_xy=[x.tolist(),y.tolist()],spacing=[.001,.18,.22,.5],
             rim=dict(limits=[2,2],added=[2,2],face_batch=4),continuous=dict(version=2))
    old = [np.delete(a,[5,7]) for a in (x,y)]
    active = np.zeros((len(x),len(y)),bool)
    active[[5,7],2:-2] = True
    active[2:-2,[5,7]] = True
    U = np.zeros((20,len(x),len(y),7))
    T = np.zeros_like(U[:10])
    g = geometry.metric(x[:,None],y[None,:],f['D'])[0]
    L = np.pi/2
    X,Y = np.cos(x[:,None]),np.cos(y[None,:])
    b = L-X
    j,t = X/b,X*Y/(f['D']+b*Y)
    T[0] = (j*t-j-t)[...,None]
    if not stationary:
        U += rng.normal(0.,.006,U.shape)
        U[1:4] += .1
        T += rng.normal(0.,.02,T.shape)
    return f,old,U,T,active


def test_exact_stencil_variation():
    f,old,U,T,active = sample()
    values,indices,pol,rows,g,base = rim_fit._columns(U,T,f,active)
    A = rim_fit._matrix(values,indices,len(rows))
    rng = np.random.default_rng(693)
    weights = rng.normal(size=(len(g),7))
    direction = np.zeros_like(U)
    direction[:10,active] = (weights[:,:1]*pol).T.reshape(10,-1,U.shape[-1])
    direction[14:,active] = weights[:,1:].T.reshape(6,-1,U.shape[-1])
    def residual(e):
        R,_ = pr.collar(U+e*direction,T,f)
        return R.reshape(4,-1)[:,rows].T.ravel()
    eps=2.e-6
    expected = (residual(eps)-residual(-eps))/(2*eps)
    np.testing.assert_allclose(A@weights.ravel(),expected,atol=8.e-8,rtol=1.e-8)


@pytest.mark.parametrize('stationary',[True,False])
def test_transfer(stationary):
    f,old,U,T,active = sample(stationary)
    before = U.copy()
    R,C = pr.collar(U,T,f)
    report = rim_prolong.correct(U,T,f,old)
    assert report['method']=='adm-coupled-jacobian'
    assert report['indices']==[[5,7],[5,7]]
    np.testing.assert_array_equal(U[:,~active],before[:,~active])
    post,gauge = pr.collar(U,T,f)
    np.testing.assert_allclose(gauge[:,active],C[:,active],atol=1.e-12)
    if stationary:
        np.testing.assert_allclose(U,0.,atol=1.e-14)
    else:
        assert np.linalg.norm(post)<np.linalg.norm(R)
        assert report['frozen_fraction'] < 1.
