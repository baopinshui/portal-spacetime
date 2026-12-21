import numpy as np
import pytest
from numpy.testing import assert_allclose
from impact_audit import Archive, Ray, audit


def _archive():
    # Conformally rescaled flat metric in nonlinear coordinates,
    # tau=t+.3 t^2, Z=z+.35 z^2+.1 t-.1 t^2. Initial Eulerian frequency 1.
    xyz0 = np.array([-.4, np.sqrt(3.)-.4, -.4])
    dx = .1
    t = np.array([0., .03, .15, .18, .32, .4])
    z = xyz0[2] + dx*np.arange(9)
    T = t[:, None, None, None]
    scale, lapse, shift, stretch = 1.+.8*T, 1.+.6*T, .1-.2*T, 1.+.7*z
    g = np.zeros((len(t), 9, 9, 9, 4, 4))
    gt = np.zeros_like(g)
    g[..., 0, 0] = shift**2 - lapse**2
    g[..., 0, 3] = g[..., 3, 0] = shift*stretch
    g[..., 3, 3] = stretch**2
    g[..., 1, 1] = g[..., 2, 2] = 1.
    gt[..., 0, 0] = -.4*shift - 1.2*lapse
    gt[..., 0, 3] = gt[..., 3, 0] = -.2*stretch
    gt = .8*g + scale[..., None, None]*gt
    g *= scale[..., None, None]
    return Archive(xyz0, dx, t, g, gt)


def test_dynamic_analytic_null_ray():
    archive = _archive()
    ray = Ray(archive, 127)
    t = ray.t
    z0 = -.2
    target = z0+.35*z0*z0 + .9*t+.4*t*t
    z = 2.*target/(1.+np.sqrt(1.+1.4*target))
    assert_allclose(ray.y[:, 2], z, atol=3.e-12, rtol=0.)
    assert_allclose(ray.y[:, 3], -.9-.8*t, atol=5.e-12, rtol=0.)
    assert_allclose(ray.y[:, 4:6], 0., atol=2.e-14)
    assert_allclose(ray.y[:, 6], 1.+.7*z, atol=4.e-12, rtol=0.)
    assert_allclose(ray.y[:, 7], t+.7*t*t+.16*t**3, atol=5.e-12, rtol=0.)
    assert_allclose(ray.omega, 1./np.sqrt(1.+.8*t), atol=5.e-12, rtol=0.)
    assert np.max(abs(ray.null)) < 1.e-11
    crossing = np.roots([.4, .9, z0+.35*z0*z0]).max()
    assert abs(ray.crossing()-crossing) < 5.e-12


def test_archive_roundtrip_and_convergence(tmp_path):
    a = _archive()
    path = tmp_path/"analytic.npz"
    np.savez(path, xyz0=a.xyz0, dx=a.dx, t=a.t, g=a.g, gt=a.gt)
    report = audit(path, 31)
    print("analytic time-dependent audit", report)
    # For this coordinate change the linear relations between p_t, t
    # and between p_z, z are preserved by RK4 to roundoff.
    assert max(report["max_null_defect"]) < 2.e-14
    assert report["max_position_difference_m"] < 1.e-9
    assert report["max_frequency_difference"] < 1.e-9
    assert report["crossing_difference_m"] < 1.e-9
    assert report["min_dlambda_dT"] > 0.
    s = report["time_continuity"]
    assert s["interior_knots"] == 4
    for key in ("metric_jump", "derivative_jump", "rhs_jump", "frequency_jump"):
        assert s[key] < 5.e-14


def test_expanding_axis_null_convergence():
    a = _archive()
    a.g[...] = np.diag([-1., 1., 1., 1.])
    a.gt[...] = 0.
    a.g[..., 3, 3] += 3.*a.t[:, None, None, None]
    a.gt[..., 3, 3] = 3.
    report = audit(a, 31)
    coarse, fine = report["max_null_defect"]
    print("expanding-axis null defects", coarse, fine)
    assert fine < coarse/13.
    assert_allclose(report["frequency_final"], 1./np.sqrt(2.2), atol=1.e-9)
    assert_allclose(report["xyz_final"][2], -.2+.8/(1.+np.sqrt(2.2)), atol=1.e-9)


def test_flat_and_frame_inconsistency():
    a = _archive()
    a.g[...] = np.diag([-1., 1., 1., 1.])
    a.gt[...] = 0.
    result = audit(a, 13)
    assert_allclose(result["z0_crossing_m"], .2, atol=1.e-14)
    assert max(result["max_null_defect"]) < 1.e-13
    assert result["time_continuity"]["increment_defect"] == 0.
    a.g[3:, ..., 0, 0] -= .01
    s = audit(a, 13)["time_continuity"]
    # Even a C1 interpolant of an incompatible pair of frames must flag
    # the mismatch of the stored increment with its endpoint derivatives.
    assert s["metric_jump"] < 1.e-14
    assert_allclose(s["increment_defect"], .01, atol=2.e-15)


def test_polynomial_gradients_and_bounds():
    a = _archive()
    x, y, z = np.meshgrid(*(v+a.dx*np.arange(9) for v in a.xyz0), indexing="ij")
    f = x**3 + y*y*z
    a.g[..., 1, 1] += a.t[:, None, None, None]**3*f
    a.gt[..., 1, 1] += 3.*a.t[:, None, None, None]**2*f
    for xyz in ([.22, 1.89, .07], [-.34, 1.34, -.3], [.37, 2.12, .365]):
        x, y, z = xyz
        t = .205
        g, dg = a.sample(t, xyz)
        assert_allclose(g[1, 1], 1.+.8*t+t**3*(x**3+y*y*z), atol=2.e-14)
        assert_allclose(dg[:, 1, 1], [.8+3.*t*t*(x**3+y*y*z), 3.*x*x*t**3,
                                      2.*y*z*t**3, y*y*t**3], atol=3.e-14)
    with pytest.raises(ValueError, match="spatial"):
        a.sample(.1, [2., 1.8, 0.])
    with pytest.raises(ValueError, match="time"):
        a.sample(-.1, [0., 1.8, 0.])


def test_cold_rim_grid_refinement():
    """Compare with analytic metric jets only while the rims are disjoint."""
    import impact_geometry as geom
    from common_space import Pair
    pair = Pair()

    class Direct:
        t = np.array([-.012, 0.])

        def sample(self, t, x, interval=None):
            ga, da, _ = geom.cold(pair, t, x, -1)
            gb, db, _ = geom.cold(pair, t, x, 1)
            return ga+gb-geom.ETA, da+db

    direct = Ray(Direct(), 776)
    errors = []
    for dx, nt in [(.004, 13), (.002, 25), (.001, 49), (.0005, 97)]:
        t = np.linspace(-.012, 0., nt)
        # Deliberately off-node. Only the tube of the ray needs storage.
        origin = np.array([-3.4*dx, np.sqrt(3.)+.005-3.5*dx, -.006-3.2*dx])
        nz = round(.012/dx)+8
        grid = np.meshgrid(np.arange(8), np.arange(8), np.arange(nz), indexing="ij")
        xyz = origin + dx*np.stack(grid, axis=-1)
        g = np.empty((nt, 8, 8, nz, 4, 4))
        gt = np.empty_like(g)
        for i, time in enumerate(t):
            ga, da, _, _ = geom.reference(pair, time, xyz, -1)
            gb, db, _, _ = geom.reference(pair, time, xyz, 1)
            g[i], gt[i] = ga+gb-geom.ETA, da+db
        ray = Ray(Archive(origin, dx, t, g, gt), 194)
        errors.append((np.linalg.norm(ray.y[-1, :3]-direct.y[-1, :3]),
                       abs(ray.omega[-1]-direct.omega[-1])))
    print("cold rim, direct final frequency", direct.omega[-1],
          "position/frequency differences, 4 to 0.5 mm", np.array(errors))
    # The coarse frequency residual is not monotone at a moving boundary.
    assert np.all(np.diff(np.array(errors)[:, 0]) < 0.)
    assert errors[-1][0] < 3.e-11 and errors[-1][1] < 4.e-9
