"""Cross-check the full-grid projection operator with independent NumPy diagnostics."""
import numpy as np
import pytest

if __package__:
    from . import constraints, projection_residual as residual
    from .geometry import L, metric
else:
    import constraints
    import projection_residual as residual
    from geometry import L, metric


def _grid():
    x = np.array([-3.1, -2., -L, -1., -.75, 0., .55, 1., L, 1.8, 2.7])
    y = np.array([-2.9, -2.2, -L, -.87, -.33, .12, .68, L, 2.15, 2.4])
    return dict(axes_xy=(x, y), D=10., spacing=[.01, .2, .2, .39]), (len(x), len(y), 7)


def _reference(f, t, info, ids, vacuum=False):
    """Use the preexisting independent probe, lowering C^a only afterwards."""
    _, dx, dy, dz = info['spacing']
    D = info['D']
    a, b, c = ids
    if vacuum:
        # Test an isolated padded Cartesian patch. Its flat reference jets
        # have no portal stress anywhere and there is no z wrapping.
        x = 4.+dx*np.arange(f.shape[1])
        y = 4.+dy*np.arange(f.shape[2])
        g = np.broadcast_to(np.diag([-1., 1., 1., 1.])[:, :, None, None],
                            (4, 4, x.size, y.size))
        p = np.zeros((2, *g.shape))
    else:
        x, y = info['axes_xy']
        g, p = metric(x[:, None], y[None, :], D)
    value = constraints._points(f, t, dx, dy, dz, x, y, D, g, p, a, b, c, not vacuum,info=info)
    full = g[:, :, a, b]+f[:10, a, b, c][constraints._SLOT]
    return value[4:], np.einsum('ijn,jn->in', full, value[:4]), full


@pytest.mark.parametrize('dynamic',[False,True])
def test_whole_graded_collar_and_gauge_repair(dynamic):
    info, shape = _grid()
    if dynamic:
        info.update(times=[.2],slicing=dict(rate=24.,start=.1,rise=.15))
    ref, x, y, dz = residual.collar_geometry(info)
    assert ref.shape == (4, 4, *shape[:2]) and dz == info['spacing'][3]
    ids = tuple(v.ravel() for v in np.meshgrid(np.arange(1, x.size-1),
                np.arange(1, y.size-1), np.arange(shape[2]), indexing='ij'))
    rng = np.random.default_rng(83)
    f = rng.normal(0., .014, (20, *shape))
    t = rng.normal(0., .15, (10, *shape))
    # Include timelike, null and spacelike coordinate lines, without
    # tipping the normal or changing the spatial signature.
    f[1] += 1.1
    f[0, :, :, ::3], f[0, :, :, 1::3] = 1., 1.2
    r, c = residual.collar(f, t, info)
    expected, gauge, g = _reference(f, t, info, ids)
    np.testing.assert_allclose(r[:, *ids], expected, atol=3.e-13, rtol=2.e-13)
    np.testing.assert_allclose(c[:, *ids], gauge, atol=3.e-14, rtol=2.e-13)
    for field in (r, c):
        assert not np.any(field[:, (0, -1)]) and not np.any(field[:, :, (0, -1)])
    absent, fast = residual.collar(f, None, info, gauge_only=True)
    assert absent is None
    np.testing.assert_array_equal(fast, c)
    # At fixed g and d_t gamma_ij, dC_mu / d(d_t g_0nu) is diagonal.
    # The Einstein constraints do not contain d_t g_0nu.
    inv00 = np.linalg.inv(g.transpose(2, 0, 1))[:, 0, 0]
    f[10:14, *ids] -= np.array([2., 1., 1., 1.])[:, None]*gauge/inv00
    after, fixed = residual.collar(f, t, info)
    np.testing.assert_allclose(after, r, atol=2.e-13)
    assert abs(fixed).max() < 3.e-14


def test_equilibrium_and_signature():
    info, shape = _grid()
    _, x, y, _ = residual.collar_geometry(info)
    f = np.zeros((20, *shape))
    t = np.zeros_like(f[:10])
    a, b = x[:, None, None], y[None, :, None]
    scale = L-np.cos(a)
    j, z = np.cos(a)/scale, np.cos(a)*np.cos(b)/(info['D']+scale*np.cos(b))
    t[0] = np.where((abs(a) <= L) & (abs(b) <= L), -j-z+j*z, 0.)
    r, c = residual.collar(f, t, info)
    assert abs(r).max() < 2.e-15 and not c.any()
    for slot, value in ((0, 1.), (4, -2.), (13, np.nan)):
        f[slot, 5, 5, 2] = value
        with np.testing.assert_raises(FloatingPointError):
            residual.collar(f, t, info)
        f[slot, 5, 5, 2] = 0.


def test_cartesian_padded_sites_and_order():
    rng = np.random.default_rng(831)
    n, w, h = 3, 9, .4
    blocks = rng.normal(0., .02, (20, n, w, w, w))
    blocks[1] += 1.3
    blocks[0] += 1.1
    frame = blocks.reshape(20, -1)
    valid = np.arange(n*w**3, dtype=np.int32).reshape(n, w, w, w)[:, 1:-1, 1:-1, 1:-1]
    ids = rng.permutation(valid.ravel())[:301]
    r, c = residual.cartesian(frame, ids, w, h)
    absent, quick = residual.cartesian(frame, ids, w, h, gauge_only=True)
    assert absent is None
    np.testing.assert_array_equal(c, quick)
    info = dict(spacing=(.01, h, h, h), D=12.)
    for k in range(n):
        mask = ids//w**3 == k
        ijk = np.unravel_index(ids[mask] % w**3, (w, w, w))
        f = blocks[:, k]
        er, ec, _ = _reference(f, np.zeros_like(f[:10]), info, ijk, vacuum=True)
        np.testing.assert_allclose(r[:, mask], er, atol=3.e-13, rtol=2.e-13)
        np.testing.assert_allclose(c[:, mask], ec, atol=3.e-14, rtol=2.e-13)
    for invalid in (-1, 0, 2*w**2+2*w, n*w**3):
        with np.testing.assert_raises(ValueError):
            residual.cartesian(frame, np.array([invalid]), w, h)
    r, c = residual.cartesian(frame, ids[:0], w, h)
    assert r.shape == c.shape == (4, 0)
