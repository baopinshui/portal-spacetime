"""Independent differentiation of both signed phases and contact work."""
from pathlib import Path
import numpy as np
from numpy.testing import assert_allclose
import pytest

if __package__:
    from . import impact_material as mat, impact_contact as ct, impact_trace as tr
    from . import impact_mesh, impact_power as pw, impact_io, impact_projection
    from . import impact_oblique as ob, impact_throat
else:
    import impact_material as mat, impact_contact as ct, impact_trace as tr
    import impact_mesh, impact_power as pw, impact_io, impact_projection
    import impact_oblique as ob, impact_throat


def test_traction_tangent_implicit_momentum():
    rng = np.random.default_rng(789)
    n = 36
    sign = rng.choice([-1., 1.], size=n)
    g = np.tile(np.diag([-1.2, 1., 1.1, .98]), (n, 1, 1))
    g[:, 0, 1:] = g[:, 1:, 0] = .13*rng.normal(size=(n, 3))
    q = np.eye(3)[None]+.05*rng.normal(size=(n, 3, 3))
    q[:, :, 2] *= sign[:, None]
    w = rng.uniform(.1, 1.3, n)
    c = .1*rng.uniform(-1., 1., (n, 3))
    r = rng.normal(size=(n, 3))
    v = rng.uniform(-.3, .3, (n, 3))
    p = mat.evaluate(g, q, v, w, c, sign).p
    dp = rng.normal(size=p.shape)
    dq = rng.normal(size=q.shape)
    dg = rng.normal(size=g.shape)
    dg += dg.swapaxes(-1, -2)
    tangent = pw._traction_rate(g, dg, q, dq, v, dp, w, c, sign, r)
    def traction(t):
        G, Q, P = g+t*dg, q+t*dq, p+t*dp
        u = mat.velocity(G, Q, P, w, c, sign)
        a = mat.evaluate(G, Q, u, w, c, sign)
        return sign*mat._mv(a.dQ, r)[:, 2]
    h = 1.e-5
    derivative = (traction(-2*h)-traction(2*h)+8.*(traction(h)-traction(-h)))/(12.*h)
    assert_allclose(tangent, derivative, rtol=1.e-9, atol=3.e-9)


def test_moving_intersection_weight_rate():
    rng = np.random.default_rng(321)
    x = np.moveaxis(np.indices((4, 5, 3)), 0, -1)[:, :, 0].reshape(-1, 3).astype(float)
    y = x.copy()
    y[:, :2] = y[:, :2] @ np.array([[.93, .27], [-.22, .86]]) + [.32, .18]
    x = np.vstack((x, y))
    x += .037*rng.normal(size=x.shape)
    v = rng.normal(size=x.shape)
    top = ct.topology(4, 5)
    ids, weights, _, _ = ct.overlay(x, top)
    assert set((ids < len(x)//2).sum(axis=1)) == {1, 2, 3}
    predicted = pw._weight_rate(x, v, ids, weights)
    h = 1.e-7
    plus, minus = ct.overlay(x+h*v, top), ct.overlay(x-h*v, top)
    assert np.array_equal(ids, plus[0]) and np.array_equal(ids, minus[0])
    assert_allclose(predicted, (plus[1]-minus[1])/(2.*h), rtol=2.e-8, atol=1.e-8)


def test_unloaded_cold_velocity():
    m = impact_mesh.Volume()
    vel = np.broadcast_to(m.v0, m.p0.shape)
    D = np.zeros_like(vel)
    g = np.broadcast_to(m.g0, vel.shape[:-1]+(4, 4))
    face = np.zeros(m.mesh.surface+(3,))
    z = face[..., :2]
    checks = [dict(active=0), dict(active=0)]
    p, vf, info = pw.rate(m, -.001, g, np.zeros_like(g), m.q0, m.p0,
                          D, D, face, z, z, z, checks)
    assert np.array_equal(vf, vel[..., 0, :])
    assert np.all(p == 0.) and info['normal_rate'] == 0.


@pytest.mark.parametrize('angle', [np.pi/6, np.pi/4])
@pytest.mark.parametrize('endpoint', [False, True])
def test_loaded_oblique_work(angle, endpoint):
    """Check the actual unrotated power and derivative of the oblique cap."""
    mesh = impact_mesh.Mesh(wall=3, angle=angle, pitch=.003, depth=.0003,
                            tangent=.006, layers=4, positive=4, negative=6,
                            integrate_weight=True, surface_quadrature=endpoint)
    m = impact_mesh.Volume(impact_throat.Throat(), mesh)
    t = .000018
    rng = np.random.default_rng(441)
    D = rng.normal(size=m.p0.shape)*1.e-8
    g = np.broadcast_to(m.g0, D.shape[:-1]+(4, 4)).copy()
    gdot = rng.normal(size=g.shape)
    gdot += gdot.swapaxes(-1, -2)
    P = m.p0.copy()
    guess = np.zeros(mesh.surface+(3,))
    slip = rng.normal(size=mesh.surface+(2,))*1.e-8
    pi = .0001*m.w[..., 0, None]*rng.normal(size=slip.shape)
    Q = m.q0 + m.gradient(D, guess)
    face, checks = ob.surface(m, t, g, Q, P, guess, D, slip, pi)
    Q[..., 0, :, :] += mat._outer(face, m.face_r)
    v, a, _, ds, dpi = ob.matter(m, g, Q, P, pi, checks)
    f = m.volume_force(a, m.dg0)[0]-m.force0
    f[..., 0, :] += ob.vector(m, dpi)
    dv = v-m.v0
    power, vf, report = pw.rate(m, t, g, gdot, Q, P, dv, f, face, pi, ds, dpi, checks)
    assert report['normal_rate'] < 1.e-11
    def displaced(e):
        U = D+e*dv
        q = m.q0+m.gradient(U, guess)
        y, _ = ob.surface(m, t+e, g+e*gdot, q, P+e*f, face, U, slip+e*ds, pi+e*dpi)
        return y
    h = 3.e-10
    fd = (displaced(h)-displaced(-h))/(2*h) + m.v0[..., 0, :]
    assert_allclose(vf, fd, atol=8.e-8)
    for j, d in enumerate(checks):
        ids, weights, n, lam = d['reaction']
        assert len(lam) > 0
        reaction = np.zeros_like(vf[j].reshape(-1, 3))
        np.add.at(reaction, ids, weights[..., None]*(n*lam[:, None])[:, None])
        direct = (1.-2.*j)*mat._dot(vf[j], reaction.reshape(vf[j].shape))
        assert_allclose(power[j]*m.vol[..., 0], direct, atol=3.e-19)
        assert abs(direct.sum()) < 1.e-16


def test_loaded_derivative_and_power():
    """Differentiate the stationary surface on one saved, nonzero-pi state."""
    path = Path(__file__).parent/'logs'/'common'/'trace_d6_lift'/'checkpoint_00000010.npz'
    if not path.exists():
        pytest.skip('no stored mixed trace')
    cfg, t, _, state, guess = impact_io.load(path)
    m = impact_mesh.Volume(impact_io.pair_from(cfg), impact_mesh.Mesh(**cfg['mesh']))
    m.gather = impact_projection.gather
    origin = np.array(cfg['origin'])
    u, ut, D, dP = state[:4]
    slip, pi = state[-2:]
    g, dg, _, xyz = m.metric(t, D, u, origin)
    Q = m.q0 + m.gradient(D, np.zeros_like(guess))
    P = m.p0+dP
    face, checks = tr.surface(m, t, g, Q, P, guess, D, slip, pi)
    Q[..., 0, :, :] += mat._outer(face, m.face_r)
    v, a, _, ds, dpi = tr.matter(m, g, Q, P, pi, checks)
    f = m.volume_force(a, dg)[0]-m.force0
    f[..., 0, :2] += dpi
    dv = v-m.v0
    gt = pw.metric_rate(m, t, xyz, dg, ut, v, origin)
    power, vf, info = pw.rate(m, t, g, gt, Q, P, dv, f, face, pi, ds, dpi, checks)
    assert info['normal_rate'] < 1.e-11 and info['face_speed'] < 1.
    assert max(map(abs, info['net_power'])) < 1.e-15*max(info['absolute_power'])
    assert np.all(abs(power).sum((1, 2, 3)) > 0.)
    def surface_at(e):
        U, d = u+e*ut, D+e*dv
        q = m.q0+m.gradient(d, np.zeros_like(face))
        metric = m.metric(t+e, d, U, origin)[0]
        y, _ = tr.surface(m, t+e, metric, q, P+e*f, face, d, slip+e*ds, pi+e*dpi)
        return y
    h = 2.e-10
    finite = (surface_at(h)-surface_at(-h))/(2.*h) + m.v0[..., 0, :]
    assert_allclose(vf, finite, atol=2.e-8)
