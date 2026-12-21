"""CPU checks of the local discrete momentum symbol against the full residual."""
from types import SimpleNamespace

import numpy as np
import pytest

if __package__:
    from .geometry import metric
    from .momentum_symbol import Symbol
    from .projection_residual import collar
else:
    from geometry import metric
    from momentum_symbol import Symbol
    from projection_residual import collar


def _case():
    x, y = np.linspace(-1., 1., 13), np.linspace(-1., 1., 14)
    x, y = 2*x+.54*x**3, 1.9*y+.64*y**3
    shape = (len(x), len(y), 7)
    q = SimpleNamespace(shape=shape, x=x, y=y, dz=.63, D=12.3)
    q.info = dict(spacing=[.01, .2, .3, q.dz], axes_xy=[x,y], D=q.D)
    ref = metric(x[:, None], y[None, :], q.D)[0].transpose(2, 3, 0, 1)[:, :, None]
    rng = np.random.default_rng(428)
    m = .09*rng.normal(size=(*shape, 3, 3))
    gamma = ref[..., 1:, 1:]+m@m.swapaxes(-1, -2)
    beta = .42*rng.normal(size=(*shape, 3))
    alpha = np.exp(.14*rng.normal(size=shape))
    g = np.empty((*shape, 4, 4))
    g[..., 1:, 1:] = gamma
    g[..., 0, 1:] = g[..., 1:, 0] = np.einsum('...ij,...j->...i', gamma, beta)
    g[..., 0, 0] = (g[..., 0, 1:]*beta).sum(-1)-alpha**2
    u = rng.normal(size=(20, *shape))
    a, b = np.triu_indices(4)
    u[:10] = (g-ref)[..., a, b].transpose(3, 0, 1, 2)
    return q, u, gamma, beta, alpha


def test_symbol_geometry_and_preconditioner():
    q, u, gamma, beta, alpha = _case()
    loc = np.s_[2:-1, 1:-3]
    s = Symbol(q, u, *loc)
    assert s.shape == alpha[loc].shape
    assert np.min(u[0]) < 1. < np.max(u[0])
    for field in (s.G, s.pre, s.vol, s.beta, s.factor, s.zero):
        assert field.dtype == np.float64 and field.flags.c_contiguous
    i, j = np.triu_indices(3)
    G = np.linalg.inv(gamma)
    np.testing.assert_allclose(s.G, G[loc][..., i,j].reshape(-1, 6), atol=3.e-15)
    np.testing.assert_allclose(s.beta, beta[loc].reshape(-1, 3), atol=3.e-15)
    np.testing.assert_allclose(s.factor, -.5/alpha[loc].ravel(), atol=3.e-15)
    det = np.linalg.det(gamma)
    vol = np.gradient(q.x)[:, None, None]*np.gradient(q.y)[None, :, None]*q.dz*np.sqrt(det)
    np.testing.assert_allclose(s.vol, vol[loc].ravel(), rtol=3.e-15)
    xh = (q.x-np.roll(q.x, 1))*(np.roll(q.x, -1)-q.x)
    yh = (q.y-np.roll(q.y, 1))*(np.roll(q.y, -1)-q.y)
    d = G[..., 0, 0]/xh[:, None, None]+G[..., 1, 1]/yh[None, :, None]+G[..., 2, 2]/q.dz**2
    weight = gamma[..., i, i]*gamma[..., j, j]/(1.+(i != j))
    pre = weight*(4.*alpha**2/(vol*d))[..., None]
    np.testing.assert_allclose(s.pre, pre[loc].reshape(-1,6), rtol=2.e-14)


@pytest.mark.parametrize('constant', [False, True])
def test_affine_momentum_response(constant):
    q, u, gamma, beta, alpha = _case()
    rng = np.random.default_rng(408)
    t = rng.normal(size=(10, *q.shape))
    loc = np.s_[1:-1, 2:-2]
    s = Symbol(q, u, *loc)
    dv = rng.normal(size=u[10:].shape)
    if constant:dv[4:] = rng.normal(size=(6,1,1,1))
    new = u.copy()
    new[10:] += dv  # also move the gauge velocities, which must cancel
    r = collar(new, t, q.info)[0]-collar(u, t, q.info)[0]
    expected = (alpha[..., None]*r[1:].transpose(1,2,3,0))[loc].reshape(-1,3)
    w = dv[4:].transpose(1,2,3,0)
    pair = np.array([[0,1,2], [1,3,4], [2,4,5]])
    full = w[..., pair]
    dw = np.stack([np.gradient(full, q.x, axis=0), np.gradient(full, q.y, axis=1),
                   (np.roll(full, -1, axis=2)-np.roll(full, 1, axis=2))/(2*q.dz)], axis=3)
    dw = dw[loc].reshape(-1,3,3,3)
    spatial = s.G[:, pair]
    principal = (np.einsum('njk,njki->ni', spatial, dw)
                 -np.einsum('njk,nijk->ni', spatial, dw))
    lower = np.einsum('nis,ns->ni', s.zero, w[loc].reshape(-1,6))
    np.testing.assert_allclose(s.factor[:, None]*(principal+lower), expected,
                               atol=8.e-14, rtol=2.e-14)


def test_bad_symbol_input():
    q, u, *_ = _case()
    loc = np.s_[1:-1,1:-1]
    with pytest.raises(ValueError):Symbol(q, u, slice(0,-1), loc[1])
    u[0,3,4,0] = 100.
    with pytest.raises(FloatingPointError):Symbol(q, u, *loc)
    u[4,3,4,0] = -100.
    with pytest.raises(FloatingPointError):Symbol(q, u, *loc)
