"""Variational and geometric tests for transverse trace inertia. CPU."""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from numpy.testing import assert_allclose

if __package__:
    from . import impact_trace as tr, impact_material as mat, impact_mesh as mesh
    from . import impact_contact as ct, impact_io, impact_throat
else:
    import impact_trace as tr, impact_material as mat, impact_mesh as mesh
    import impact_contact as ct, impact_io, impact_throat


@pytest.fixture(scope='module', params=[False, True])
def prism(request):
    return mesh.Volume(impact_throat.Throat(), mesh.Mesh(
        pitch=.003, depth=.0003, layers=4, positive=3, negative=6,
        tangent=.006, integrate_weight=True, surface_quadrature=request.param))


def test_seed_no_discontinuity(prism):
    m = prism
    D = np.zeros_like(m.p0)
    face = np.zeros(m.mesh.surface + (3,))
    g = np.broadcast_to(m.g0, D.shape[:-1] + (4, 4))
    Q = m.q0 + m.gradient(D, face)
    slip, pi = tr.seed(face, D)
    live, checks = tr.surface(m, -.0002, g, Q, m.p0, face, D, slip, pi)
    assert_allclose(live, face, atol=0., rtol=0.)
    assert_allclose(tr.wall_gap(m, -.0002, D, live), 0., atol=0.)
    v, a, H, ds, dpi = tr.matter(m, g, Q, m.p0, pi, checks)
    assert_allclose(ds, 0., atol=0.)
    assert_allclose(dpi, 0., atol=0.)
    assert_allclose(v, np.broadcast_to(m.v0, D.shape), atol=0., rtol=0.)
    assert_allclose(H, mat._dot(m.p0, m.v0)-m.ref.L, atol=0., rtol=0.)
    assert_allclose(a.dg, m.ref.dg, atol=0., rtol=0.)


def test_tilted_rim_changes_view_without_changing_contact(prism):
    m = prism
    D = np.zeros_like(m.p0)
    face = np.zeros(m.mesh.surface + (3,))
    # dx / |dz| = 1, so the initial 30 degree projection folds. All
    # triangles become regular for an angle above 45 degrees.
    D[:, 0, 0, :, :, 0] = m.nodes/m.pair.gamma
    D[:, 1, 0, :, :, 0] = -m.nodes/m.pair.gamma
    assert_allclose(tr.wall_gap(m, -.0001, D, face), 0., atol=0.)
    # Real penetration remains detectable from either viewing direction.
    for angle in (np.pi/6, np.pi/3):
        assert np.all(tr.wall_gap(m, .00001, D, face, angle) < -1.e-6)


def test_exact_split_hamiltonian_derivatives(prism):
    """Vary both canonical momenta, all 9 Q entries and the metric."""
    m = prism
    rng = np.random.default_rng(675)
    def random(x):
        return rng.normal(size=x.shape)
    P = m.p0.copy()
    g = np.broadcast_to(m.g0, P.shape[:-1] + (4, 4)).copy()
    Q = np.broadcast_to(m.q0, P.shape + (3,)).copy()
    Q += .01*random(Q)
    scale = m.w[..., None]
    P += .03*scale*random(P)
    pi = .02*scale[..., 0, :]*random(P[..., 0, :2])
    v, a, H, ds = tr.constitutive(m, g, Q, P, pi)
    dP, dp, dQ = random(P)*scale, random(pi)*scale[..., 0, :], random(Q)
    dg = random(g)
    dg += dg.swapaxes(-1, -2)
    def energy(e):
        return tr.constitutive(m, g+e*dg, Q+e*dQ, P+e*dP, pi+e*dp)[2]
    h = 1.e-5
    numerical = ((energy(-2*h)-energy(2*h)) + 8.*(energy(h)-energy(-h)))/(12.*h)
    expected = mat._dot(v, dP) - (a.dQ*dQ).sum((-1, -2)) - (a.dg*dg).sum((-1, -2))
    expected[..., 0] += mat._dot(ds, dp)
    assert_allclose(numerical/scale[..., 0], expected/scale[..., 0], atol=2.e-8, rtol=2.e-9)
    assert_allclose(a.p, P, atol=3.e-16, rtol=2.e-13)
    # -2 dg^{0a} g_{a0} is the Hamiltonian density and 2 dg^{0a}
    # g_{ai} the total canonical momentum of the moving cell.
    row = 2.*np.einsum('...a,...ab->...b', a.dg[..., 0, :], g)
    assert_allclose(row[..., 0], -H, atol=2.e-15, rtol=2.e-13)
    assert_allclose(row[..., 1:], P, atol=2.e-15, rtol=2.e-13)


def test_loaded_trace_momentum_and_stationarity(prism):
    m = prism
    D = np.zeros_like(m.p0)
    face = np.zeros(m.mesh.surface + (3,))
    t = .000035
    g = np.broadcast_to(m.g0, D.shape[:-1] + (4, 4))
    Q = m.q0 + m.gradient(D, face)
    slip, pi = tr.seed(face, D)
    # Each side has independent velocity even at a loaded contact.
    pi[:, :, ..., 1] = .001*m.w[..., 0]*np.array([1., -1.])[:, None, None]
    live, checks = tr.surface(m, t, g, Q, m.p0, face, D, slip, pi)
    assert np.min(tr.wall_gap(m, t, D, live)) >= -1.e-13
    Q[..., 0, :, :] += mat._outer(live, m.face_r)
    v, a, H, ds, dpi = tr.matter(m, g, Q, m.p0, pi, checks)
    force, traction = m.volume_force(a, np.zeros_like(m.dg0))
    base = m.volume_force(m.ref, np.zeros_like(m.dg0))[0]
    force -= base
    force[..., 0, :2] += dpi
    nodal = (m.vol[..., None] * force).sum(axis=(2, 3, 4))
    x = m.xface + t*m.v0[..., 0, :] + live
    for j, check in enumerate(checks):
        assert check['active'] > 0
        assert check['relative_force'] < 5.e-10
        assert check['gap'] >= -1.e-13
        ids, weights, n, lam = check['reaction']
        assert np.all(lam > 0)
        reaction = np.zeros_like(x[j].reshape(-1, 3))
        np.add.at(reaction, ids, weights[..., None] * (n * lam[:, None])[:, None])
        reaction = (1.-2.*j)*reaction.reshape(x[j].shape)
        assert_allclose(nodal[j], reaction.sum((1, 2)), atol=1.e-17)
        assert_allclose(nodal[j].sum(0), 0., atol=1.e-17)
        assert_allclose(np.cross(x[j], reaction).sum((0, 1, 2)), 0., atol=1.e-17)
        residual = traction[j] - (1.-2.*j)*m.vol[..., 0, None]*m.f0[j] + reaction
        assert_allclose(residual[..., :2], m.vol[..., 0, None]*dpi[j], atol=2.e-18)
        assert_allclose(residual[..., 2], 0., atol=1.e-17)
    assert np.max(abs(ds[:, 0] - ds[:, 1])) > 1.e-5


def test_failed_dense_stage():
    """Replay the actual k2 that previously crossed 3.63 light speeds."""
    path = Path(__file__).parent/'logs'/'common'/'central_dense'
    if not (path/'algebra.npz').exists() or not (path/'before.npz').exists():
        pytest.skip('no stored dense-stage replay')
    cfg, t, _, state, _ = impact_io.load(path/'before.npz')
    m = mesh.Volume(impact_io.pair_from(cfg), mesh.Mesh(**cfg['mesh']))
    with np.load(path/'algebra.npz') as a:
        x = a['x']
        h = (x[0, 2]-m.xface[0, 0, 0, 2])/m.pair.v - t
        previous = a['initial']
        slip = previous[:, :2] - state[2][0, ..., 0, :2].reshape(-1, 2)
        # Recover D at the inward label from the exact endpoint stencil.
        axis = np.linalg.inv(m.hat[..., 0, :, :])[..., 2].reshape(-1, 3)*m.widths[0]
        delta = a['Q'] - m.q0[..., 0, :, :].reshape(-1, 3, 3)
        D = mat._mv(delta, axis)
        trial = previous.copy()
        trial[:, :2] = D[:, :2] + slip
        y, report = tr.normal(x, a['base'], a['g'], a['Q'], a['p'], a['w'], a['c'],
                              a['sgn'], a['vol'], a['r'], a['force0'],
                              (a['tri'], a['edges']), trial, np.zeros_like(slip))
    speed = np.linalg.norm((y-previous)/h + m.v0[..., 0, :].reshape(-1, 3), axis=1)
    assert speed.max() < .81
    assert report['relative_force'] < 5.e-10
    assert report['contact_error'] < 1.e-13
    assert ct.overlay(x+y, m.top)[3].min() >= -1.e-13


@pytest.mark.parametrize('matched', [False, True])
@pytest.mark.parametrize('endpoint', [False, True])
def test_return_path_and_spin(matched, endpoint):
    """The unsymmetrized commuting branch must reproduce every nodal force.

    Both branches must retain total momentum and the exact directed
    torque. Removing the skew transfers this torque to the subcell mode.
    """
    xyz = np.moveaxis(np.indices((15, 16, 15)), 0, -1)
    h = .73
    x = np.array([5.8, 6.2, 7.7])*h
    y = np.array([7.9, 5.1, 7.1])*h
    dpi = np.array([-.28, .44, 0.])
    pi = np.array([.15, -.36, 0.])
    jump = np.array([.18, .29, .05])
    sign = 1.3
    scale = sign/h**3
    scatter = tr.impact_projection.scatter if matched else mesh.scatter
    material = SimpleNamespace(mesh=SimpleNamespace(dx=h, surface_quadrature=endpoint),
                               pair=SimpleNamespace(h=.5),
                               vol=np.array([[.25*sign]]), xface=y[None],
                               v0=np.zeros((1, 1, 3)))
    collision = SimpleNamespace(material=material, origin=np.zeros(3), scatter=scatter,
                                xyz=xyz*h, config={'commuting': matched})
    checks = [dict(jump=jump, dpi=dpi[:2])]
    g = np.diag([-1., 1., 1., 1.])[None, None]
    stats = {}
    raw = tr.return_flux(collision, 0., np.zeros((1, 3)), x[None, None], g,
                         pi[None, :2], checks, stats)
    pi = (.75 if endpoint else 1.)*pi
    virial = np.outer(dpi, x-y) - np.outer(pi, jump)
    assert_allclose(stats['stress_integral'], sign*virial, atol=4.e-15)
    def rate(T):
        return sum((np.roll(T[..., i], 1, i) - np.roll(T[..., i], -1, i))/(2*h)
                   for i in range(3))
    def torque(B):
        return np.cross(xyz*h, B).sum((0, 1, 2))*h**3
    directed = rate(raw)
    assert_allclose(directed.sum((0, 1, 2)), 0., atol=2.e-15)
    angular = (np.cross(x-y, dpi) - np.cross(jump, pi))*sign
    assert_allclose(stats['directed_torque'], angular, atol=5.e-15)
    assert_allclose(torque(directed), angular, atol=5.e-15)
    symmetric = rate(.5*(raw+raw.swapaxes(-1, -2)))
    assert_allclose(symmetric.sum((0, 1, 2)), 0., atol=2.e-15)
    assert_allclose(torque(symmetric), 0., atol=5.e-15)
    if matched:
        def deposit(x, p):
            dst = np.zeros(xyz.shape[:3]+(4, 4))
            qty = np.zeros((1, 4, 4))
            qty[0, 0, 1:] = p*scale
            scatter(dst, x[None], h, collision.origin, qty)
            return dst[..., 0, 1:]
        expected = deposit(x, dpi) - deposit(y, dpi)
        e = .001
        def sample(t):
            return deposit(x+t*jump, pi)
        expected -= (sample(-2*e)-sample(2*e)+8*(sample(e)-sample(-e)))/(12*e)
        assert_allclose(directed, expected, atol=2.e-13, rtol=1.e-11)
