import math
import numpy as np
import pytest
from numpy.testing import assert_allclose
from oblique_contact import Phase, normal_contact, scatter


n = np.array([0., 0., 1.])
zero = np.zeros(3)


def theta_face(sign, x, angle, load=0.):
    """Same theta-face coefficients as elastic.cu, rotated tangents.

    Apply normal stretch only. Pick J so that w A (J^2 - 1) = load.
    """
    w = math.cos(x)
    d = -.5 * w / (math.pi/2 - w)
    coeff = np.array([d, 0., d])
    c, s = math.cos(angle), math.sin(angle)
    J = math.sqrt(1. + load / (3.*w + .5*sign*d))
    F = np.array([[c, s, 0.], [-s, c, 0.], [0., 0., J]])
    return Phase(sign, w, coeff, F), coeff, F


def physical_traction(a, coeff, F, k, v):
    """Independent complex-step derivative of Cauchy stress on moving plane."""
    h = 1.e-24
    inv = np.linalg.inv(np.eye(3) - 1j*h*np.outer(v, k))
    f = F @ inv
    normal = inv.T @ n
    normal = normal / np.sqrt(normal @ normal)
    B = f @ f.T
    J = np.linalg.det(f)
    C = np.diag(3. + a.sign*coeff/a.w)
    K = C + (6.*J + 3.*J**2)*np.linalg.inv(B)
    U = .5*np.trace(C @ B) + 6.*J + 1.5*J**2
    stress = a.w * (f.T @ K @ f - U*np.eye(3))
    # Subtract the change in direction of the base pressure.
    return ((stress - a.pressure(n)*np.eye(3)) @ normal).imag / h


@pytest.mark.parametrize("sign", [1, -1])
def test_full_impedance_normal_characteristics_and_release(sign):
    F = np.array([[1., -.2, .25], [.3, .85, 0.], [.4, .09, 1.08]])
    a = Phase(sign, .85, [.1, .03, -.18], F)
    b = Phase(sign, .35, [-.1, .11, .05], F.T)
    za, zb = a.impedance(n), b.impedance(n)
    for phase, Z in ((a, za), (b, zb)):
        assert_allclose(Z, Z.T, atol=2.e-14)
        assert_allclose(Z @ np.linalg.solve(phase.M, Z),
                        phase.w**2 * phase.symbol(n), atol=2.e-14)
        # Off-diagonal compliance is essential in this case.
        assert np.linalg.norm(np.linalg.solve(Z, n)[:2]) > 1.e-3
    va, vb = np.array([.03, .05, .1]), np.array([.03, .01, -.01])
    ta, tb = np.array([.05, .02, .1]), np.array([-.1, .02, .01])
    out = normal_contact(a, b, n, va, vb, ta, tb)
    assert out.pressure > 0.
    assert_allclose(out.left @ n, out.right @ n, atol=1.e-15)
    assert_allclose(ta - za @ (out.left - va), out.pressure*n, atol=5.e-16)
    assert_allclose(tb + zb @ (out.right - vb), out.pressure*n, atol=5.e-16)
    assert_allclose(out.signed_traction, sign*out.pressure*n)
    opening = normal_contact(a, b, n, -va, -vb, ta, tb)
    assert opening.pressure == 0. and n @ (opening.right - opening.left) > 0.
    assert_allclose(ta - za @ (opening.left + va), zero, atol=5.e-16)
    assert_allclose(tb + zb @ (opening.right + vb), zero, atol=5.e-16)


def test_slide_and_independent_shear_reflection():
    a, b = Phase(1, .13), Phase(1, .74)
    va, vb = np.array([.2, .06, 0.]), np.array([-.1, .08, 0.])
    res = normal_contact(a, b, n, va, vb)
    assert res.pressure == 0.
    assert_allclose(res.left, va)
    assert_allclose(res.right, vb)
    # An incoming shear pulse must reflect freely, not be welded across.
    shear = scatter(a, b, n, [.65, 0., 0.], [0., 1., 0.])
    assert_allclose(shear.left, [0., 2., 0.], atol=2.e-14)
    assert_allclose(shear.right, zero, atol=2.e-14)
    assert abs(shear.pressure) < 1.e-14


@pytest.mark.parametrize("sign", [1, -1])
@pytest.mark.parametrize("w", [1., .37, 1.e-9])
def test_longitudinal_normal_transmission(sign, w):
    a, b = Phase(sign, 1.), Phase(sign, w)
    # c_L=1/sqrt(2), c_T=1/2. Z_L=6 sqrt(2) w.
    Z = np.diag([6., 6., 6.*math.sqrt(2.)])
    assert_allclose(a.impedance(n), Z, atol=1.e-14)
    for side, direction in zip(a.branches(n, zero), (-1., 1.)):
        assert_allclose(side.Z, direction*Z, atol=1.e-14)
    res = scatter(a, b, n, zero, n)
    r = (1.-w)/(1.+w)
    assert_allclose(res.left - n, r*n, atol=2.e-14)
    assert_allclose(res.right, (1.+r)*n, atol=2.e-14)
    assert_allclose(res.signed_traction, sign*w*(1.+r)*(Z @ n), rtol=1.e-13)
    assert_allclose(r*r + w*(1.+r)**2, 1., atol=2.e-15)
    riemann = normal_contact(a, b, n, n, zero, Z @ n)
    assert_allclose(riemann.right, res.right, atol=2.e-14)


def test_oblique_p_wave_analytic_conversion():
    # Independent P/SV resolution at 30 degrees in two identical isotropic
    # media. Tangential slowness conservation gives sin(theta_S)=1/sqrt(8).
    a = Phase(1, 1.)
    s, c = .5, math.sqrt(.75)
    u, q = math.sqrt(.125), math.sqrt(.875)
    t = np.array([math.sqrt(.5), 0., 0.])
    inc = np.array([s, 0., c])
    res = scatter(a, a, n, t, inc)
    r = 2.*q*u*s / (c*(q*q-u*u) + 2.*q*u*s)
    sv = math.sqrt(2.)*c*s*(1.-r)/(q*q-u*u)
    reflected = r*np.array([s, 0., -c]) + sv*np.array([q, 0., u])
    transmitted = (1.-r)*inc - sv*np.array([q, 0., -u])
    assert_allclose(res.left-inc, reflected, atol=2.e-14)
    assert_allclose(res.right, transmitted, atol=2.e-14)
    assert_allclose(n @ (res.left-res.right), 0., atol=1.e-14)
    assert abs(res.left[0]-res.right[0]) > 1.
    op, ip = a.branches(n, t)
    flux = inc @ ip.Z @ inc
    assert_allclose(-reflected @ op.Z @ reflected / flux, r, atol=1.e-14)
    assert_allclose(transmitted @ ip.Z @ transmitted / flux, 1.-r, atol=1.e-14)


@pytest.mark.parametrize("sign", [1, -1])
@pytest.mark.parametrize("load", [0., .6])
def test_rotated_unequal_theta_faces(sign, load):
    left = theta_face(sign, .9*math.pi/2, .15, load)
    right = theta_face(sign, .6*math.pi/2, .15+math.pi/3, load)
    a, b = left[0], right[0]
    t = np.array([.55, .32, 0.])
    for phase, coeff, F in (left, right):
        assert_allclose(phase.pressure(n), load, atol=1.e-14)
        minus, plus = phase.branches(n, t)
        assert_allclose(minus.Z, -plus.Z.T, atol=2.e-14)
        assert np.linalg.eigvalsh(plus.Z + plus.Z.T)[0] > 0.
        for branch in (minus, plus):
            for alpha, v, p in zip(branch.alpha, branch.velocity.T, branch.traction.T):
                k = t + alpha*n
                assert_allclose(phase.symbol(k) @ v, phase.M @ v, atol=1.e-13)
                assert_allclose(physical_traction(phase, coeff, F, k, v), p,
                                atol=2.e-14)
    ao, ai = a.branches(n, t)
    bi, bo = b.branches(n, t)
    vi, ui = np.array([.2, -.13, 1.]), np.array([.07, .15, -.1])
    out = scatter(a, b, n, t, vi, ui)
    vo, uo = out.left-vi, out.right-ui
    assert_allclose(n @ (out.left-out.right), 0., atol=1.e-14)
    assert_allclose(ai.Z @ vi + ao.Z @ vo, out.pressure*n, atol=2.e-14)
    assert_allclose(bi.Z @ ui + bo.Z @ uo, out.pressure*n, atol=2.e-14)
    incoming = vi @ ai.Z @ vi - ui @ bi.Z @ ui
    outgoing = uo @ bo.Z @ uo - vo @ ao.Z @ vo
    assert_allclose(outgoing, incoming, rtol=1.e-14)
    # Reverse which side defines the common normal.
    reverse = scatter(b, a, -n, t, ui, vi)
    assert_allclose(reverse.left, out.right, atol=1.e-14)
    assert_allclose(reverse.right, out.left, atol=1.e-14)
    assert_allclose(reverse.signed_traction, -out.signed_traction, atol=2.e-14)


def test_invalid_interface_or_regime():
    a = Phase(1, 1.)
    with pytest.raises(ValueError, match="unlike"):
        normal_contact(a, Phase(-1, 1.), n, n, zero)
    with pytest.raises(ValueError, match="positive weight"):
        Phase(1, 0.)
    with pytest.raises(ValueError, match="propagating"):
        scatter(a, a, n, [1.5, 0., 0.], n)
    with pytest.raises(ValueError, match="background pressure"):
        scatter(a, Phase(1, 1., F=np.diag([1., 1., 1.15])), n, zero, n)
    with pytest.raises(ValueError, match="shear"):
        tilted = Phase(1, 1., F=np.eye(3) + .2*np.outer(n, [1., 0., 0.]))
        scatter(tilted, tilted, n, zero, n)


def test_random_oblique_pairs():
    rng = np.random.default_rng(119778)
    peak = np.zeros(5)
    for i in range(512):
        sign = (-1)**i
        load = rng.uniform(0., .9)
        left, right = [theta_face(sign, rng.uniform(0., 1.5),
                                  rng.uniform(0., 2.*np.pi), load) for _ in range(2)]
        a, b = left[0], right[0]
        angle = rng.uniform(0., 2.*np.pi)
        t = np.array([np.cos(angle), np.sin(angle), 0.])*rng.uniform(0., 1.12)
        vi, ui = rng.normal(size=(2, 3))
        out = scatter(a, b, n, t, vi, ui)
        vo, uo = out.left-vi, out.right-ui
        ao, ai = a.branches(n, t)
        bi, bo = b.branches(n, t)
        incoming = vi @ ai.Z @ vi - ui @ bi.Z @ ui
        outgoing = uo @ bo.Z @ uo - vo @ ao.Z @ vo
        independent = max(
            np.linalg.norm(physical_traction(a, left[1], left[2], t+r*n, v) - p)
            for r, v, p in zip(ai.alpha, ai.velocity.T, ai.traction.T))
        peak = np.maximum(peak, [abs(n @ (out.left - out.right)),
                                np.linalg.norm(ai.Z @ vi + ao.Z @ vo - out.pressure*n),
                                np.linalg.norm(bi.Z @ ui + bo.Z @ uo - out.pressure*n),
                                abs(outgoing/incoming - 1.), independent])
    print("512 pairs, maximum errors (normal velocity, L/R traction,"
          " relative power, independent stress)", peak)
    assert np.all(peak < 1.e-12)
