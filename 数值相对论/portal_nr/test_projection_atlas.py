"""Manufactured elliptic potentials on the collar and both vacuum sheets."""
from types import SimpleNamespace

import numpy as np
import pytest

if __package__:
    from . import blocks, cartesian
    from .projection_atlas import ProjectionAtlas
else:
    import blocks, cartesian
    from projection_atlas import ProjectionAtlas


def mesh():
    # Both meridional axes are graded. Keep the manufactured solution well
    # clear of the Dirichlet data when checking cubic reproduction.
    # At this spacing unrestricted cubic interpolation would touch the
    # prescribed y edge. Its uninitialized values may never enter the RHS.
    u = np.linspace(-1., 1., 33)
    u *= .7 + .3*u*u
    nz, D = 16, 2*np.pi/.6
    dz = 2*np.pi*D/nz
    return SimpleNamespace(D=D, x=5.5*u, y=7.*u, nx=len(u), ny=len(u),
                           z=np.arange(nz)*dz, dz=dz, c=SimpleNamespace(nz=nz),
                           shape=(len(u), len(u), nz), info=dict(exterior_until=12.4))


def test_static_collar_only():
    q = mesh()
    a = ProjectionAtlas(q)
    u = np.ones((4, *q.shape))
    a.exchange(u.reshape(4, -1), a.empty())
    expected = np.zeros_like(u)
    expected[:, 5:-5, 5:-5] = 1.
    np.testing.assert_array_equal(u, expected)
    np.testing.assert_array_equal(a.collar_active, expected[0] > 0.)
    assert a.collar_owned.sum() == (q.nx-2)*(q.ny-2)
    assert a.unpack(None) == () and a.pack(()) is None
    with pytest.raises(ValueError):
        a.exchange(u[:3], ())


def test_guard_for_new_fine_cells():
    q=mesh()
    q.info['adm_transfer']=True
    q.info['atlas']=spec=blocks.layout(q,h=1.,cut=4.)
    a=ProjectionAtlas(q)
    assert len(a.levels)==2
    radius=q.info['projection_support']
    assert radius>=q.info['exterior_until']+np.pi/2-1.e-12
    assert radius<=spec['front']-4*spec['h']
    for active,level in zip(a.active,a.levels):
        _,_,distance,live,_=level.regions()
        np.testing.assert_array_equal(active[level.interior],live & (distance<radius))
        assert not np.any(active[level.interior[distance>=spec['front']-3.5*spec['h']]])


def _collar(x, y, periodic):
    x, y, periodic = np.broadcast_arrays(x, y, periodic)
    return np.array([x*y + .03*y**3 + periodic, .5*x-y, 2.-x*x, 1.+x*y])


def _vacuum(x, y, z):
    return np.array([x*x + .002*z**3 - y, x-y, z, 1.+.01*x*y])


def _check_inner(q, level, field):
    sheet, xyz, _, _, donor = level.regions()
    x, y, z, _ = cartesian.inverse(sheet[donor], *xyz[donor].T, q.D)
    # Check the periodic interpolation separately at the branch of atan2.
    t = z/q.dz
    start = np.floor(t).astype(int)-1
    assert (start < 0).any() and (start+3 >= q.c.nz).any()
    periodic = np.zeros_like(t)
    for j in range(4):
        v = np.sin(q.z[(start+j) % q.c.nz]/q.D)
        for k in range(4):
            if j != k:
                v *= (t-start-k)/(j-k)
        periodic += v
    expected = _collar(x, y, periodic)
    J = cartesian.forward(x, y, z, q.D)[-1]
    expected[1:] = np.einsum('nij,jn->in', J, expected[1:])
    np.testing.assert_allclose(field[:, level.interior[donor]], expected, atol=2.e-13, rtol=2.e-14)


def _check_edge(q, u):
    i, j = blocks.edge(q)
    k = np.arange(q.c.nz)
    i, j, k = (v.ravel() for v in np.broadcast_arrays(i[:, None], j[:, None], k))
    sheet, X, Y, Z, J = cartesian.forward(q.x[i], q.y[j], q.z[k], q.D)
    # Away from the prescribed (independent) collar data, every Cartesian
    # stencil sees the same cubic in its native coordinates.
    ok = np.hypot(np.hypot(X, Y)-q.D, Z) > 8.
    assert set(sheet[ok]) == {0, 1}
    received = u[:, i[ok], j[ok], k[ok]]
    received[1:] = np.einsum('nij,jn->in', J[ok], received[1:])
    np.testing.assert_allclose(received, _vacuum(X[ok], Y[ok], Z[ok]), atol=3.e-12, rtol=2.e-14)


def _check_polynomial(q, xyz, values, margin):
    d = np.hypot(np.hypot(*xyz[:, :2].T)-q.D, xyz[:, 2])
    ok = (d > 4.+margin) & (d < q.info['atlas']['front']-margin-2.)
    assert ok.any()
    np.testing.assert_allclose(values[:, ok], _vacuum(*xyz[ok].T), atol=3.e-12, rtol=2.e-14)


@pytest.mark.parametrize('refined', [True, False])
def test_global_exchange(refined):
    q = mesh()
    q.info['atlas'] = spec = blocks.layout(q, h=1., cut=4.)
    if not refined:
        spec['fine'] = []
    a = ProjectionAtlas(q)
    assert len(a.levels) == 1+int(refined)
    assert a.collar_owned[q.nx//2, q.ny//2]
    assert not a.collar_owned[blocks.edge(q)].any()
    assert np.any(a.collar_active[:, :, 0] & ~a.collar_owned)
    fields = a.empty()
    u = _collar(q.x[:, None, None], q.y[None, :, None], np.sin(q.z/q.D))
    u[:, ~a.collar_active] = np.nan
    for level, field, active, sites in zip(a.levels, fields, a.active, a.sites):
        _, xyz, dist, evolve, _ = level.regions()
        np.testing.assert_array_equal(sites, level.interior[evolve])
        np.testing.assert_array_equal(active[level.interior], evolve & (dist < spec['front']-2*level.h))
        assert not active[level.ghost].any()
        field.fill(np.nan)
        field[:, sites] = _vacuum(*xyz[evolve].T)
    a.exchange(u, fields)
    assert np.isfinite(u).all()
    _check_edge(q, u)
    swaps = 0
    for level, field, active in zip(a.levels, fields, a.active):
        assert np.isfinite(field).all()
        _check_inner(q, level, field)
        dst, src, miss, _, xyz = level.halo()
        np.testing.assert_array_equal(field[:, dst], field[:, src])
        swaps += np.sum((level.keys[dst//level.w**3, 0] != level.keys[src//level.w**3, 0]) & active[src])
        _, r, d, _, _ = level.regions()
        assert not np.any(field[:, level.interior[d >= spec['front']-2*level.h]])
        if level.fine:
            _check_polynomial(q, xyz, field[:, miss], 5.2)
        else:
            assert not np.any(field[:, miss])
            if refined:
                parent = np.repeat(level.covered, level.n**3)
                _check_polynomial(q, r[parent], field[:, level.interior[parent]], 2.2)
    assert swaps > 0
    packed = a.pack(fields)
    assert packed.shape == (4, blocks.size(spec))
    for level, old, new in zip(a.levels, fields, a.unpack(packed)):
        np.testing.assert_array_equal(new[:, level.interior], old[:, level.interior])
        assert not np.any(new[:, level.ghost])
    # Send distinct sheet values through the branch cut on a second sweep.
    for level, field, active in zip(a.levels, fields, a.active):
        field[0, active] = 10.+level.keys[np.flatnonzero(active)//level.w**3, 0]
    a.exchange(u, fields)
    for level, field, active in zip(a.levels, fields, a.active):
        dst, src, *_ = level.halo()
        bank, _ = level.positions(dst[active[src]])
        np.testing.assert_array_equal(field[0, dst[active[src]]], 10.+bank)
