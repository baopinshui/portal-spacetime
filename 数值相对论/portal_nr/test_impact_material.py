import numpy as np
import pytest
from numpy.testing import assert_allclose
from impact_material import evaluate, mass_terms, invert, velocity, momentum, jacobian


def _sample(n, seed=101):
    rng = np.random.default_rng(seed)
    R = np.eye(3) + .15*rng.normal(size=(n, 3, 3))
    gamma = R.swapaxes(-1, -2) @ R
    alpha = rng.uniform(.6, 1.7, size=n)
    beta = rng.normal(size=(n, 3))*.5
    g = np.empty((n, 4, 4))
    g[:, 1:, 1:] = gamma
    g[:, 0, 1:] = g[:, 1:, 0] = np.einsum("nij,nj->ni", gamma, beta)
    g[:, 0, 0] = (g[:, 0, 1:]*beta).sum(-1) - alpha**2
    Q = np.eye(3) + .16*rng.normal(size=(n, 3, 3))
    Q[::2, :, 1] *= -1.
    V = rng.normal(size=(n, 3))
    V *= (rng.uniform(0., .96, n) / np.linalg.norm(V, axis=-1))[:, None]
    v = alpha[:, None]*np.linalg.solve(R, V[:, :, None])[..., 0] - beta
    w = rng.uniform(.01, 1., n)
    coeff = rng.uniform(-.86, .86, size=(n, 3))*w[:, None]
    sign = np.where(np.arange(n) % 4 < 2, 1., -1.)
    return g, Q, v, w, coeff, sign


def _covariant(g, Q, v, w, coeff, sign):
    # Independent label-space law U(B), including the four-dimensional
    # inverse metric and determinant. Local orientation is held fixed for
    # complex-step differentiation of the positive reference Jacobian.
    inv = np.linalg.inv(g)
    P = np.column_stack((-v, np.eye(3)))
    dX = np.linalg.solve(Q, P)
    B = dX @ inv @ dX.T
    J = np.sqrt(np.linalg.det(B))
    C = np.diag(3.*w + sign*coeff)
    energy = sign*(.5*np.trace(C @ B) + w*(6.*J + 1.5*J**2))
    K = sign*(C + w*(6.*J+3.*J**2)*np.linalg.inv(B))
    T = inv @ dX.T @ K @ dX @ inv - energy*inv
    jac = np.linalg.det(Q)
    vol = np.sign(jac.real)*jac*np.sqrt(-np.linalg.det(g))
    return -vol*energy, .5*vol*T


def test_derivatives_against_covariant_action():
    g, Q, v, w, c, sign = _sample(12)
    L, p, dQ, dg = evaluate(g, Q, v, w, c, sign)
    h = 1.e-24
    for j in range(len(g)):
        args = [a[j] for a in (g, Q, v, w, c, sign)]
        action, stress = _covariant(*args)
        assert_allclose(action, L[j], rtol=5.e-14, atol=1.e-14)
        assert_allclose(stress, dg[j], rtol=3.e-13, atol=2.e-13)
        assert_allclose(dg[j], dg[j].T, atol=1.e-15)
        for k, grad in enumerate((dg[j], dQ[j], p[j])):
            for idx in np.ndindex(grad.shape):
                if k == 0 and idx[0] < idx[1]:
                    continue
                direction = np.zeros_like(grad)
                direction[idx] = 1.
                if k == 0:
                    direction[idx[::-1]] = 1.
                trial = args.copy()
                trial[k] = args[k] + 1j*h*direction
                derivative = _covariant(*trial)[0].imag / h
                assert_allclose(derivative, (direction*grad).sum(),
                                atol=1.e-13, rtol=2.e-13)


def test_fixed_material_momentum_and_jacobian():
    g, Q, v, w, c, sign = _sample(1000)
    a = evaluate(g, Q, v, w, c, sign)
    mass = mass_terms(g, Q, w, c, sign)
    assert_allclose(momentum(g, v, *mass), a.p, atol=2.e-13, rtol=2.e-13)
    recovered = velocity(g, Q, a.p, w, c, sign)
    print("1000-point max velocity error", np.max(np.abs(recovered-v)))
    assert_allclose(recovered, v, atol=7.e-14, rtol=3.e-14)
    jac = jacobian(g, v, *mass)
    assert np.all(np.linalg.eigvalsh(sign[:, None, None]*jac) > 0.)
    # Compare all columns against a fourth-order derivative of the direct
    # momentum, independent of the mass_terms implementation.
    for i, dv in enumerate(2.e-5*np.eye(3)):
        def p(delta):
            return evaluate(g, Q, v+delta*dv, w, c, sign).p
        derivative = ((p(-2.) - p(2.)) + 8.*(p(1.) - p(-1.)))/(12.*2.e-5)
        assert_allclose(derivative, jac[..., i], rtol=1.e-8, atol=8.e-9)


def test_nodal_integration_and_broadcasting():
    g, Q, v, w, c, sign = _sample(32)
    weights = np.array([.08, .2, .7, 1.3])
    Qs = np.stack((Q, 1.05*Q, .78*Q, Q.swapaxes(-1, -2)), axis=1)
    args = (w[:, None], c[:, None], sign[:, None])
    a = evaluate(g[:, None], Qs, v[:, None], *args)
    mass = mass_terms(g[:, None], Qs, *args)
    total = [np.einsum("k,nk...->n...", weights, x) for x in mass]
    p = np.einsum("k,nki->ni", weights, a.p)
    assert_allclose(invert(g, p, *total), v, atol=3.e-14)
    assert_allclose(momentum(g, v, *total), p, atol=3.e-13)
    # Inverting a global sign in all terms must leave the velocity unchanged.
    assert_allclose(invert(g, -p, *[-x for x in total]), v, atol=3.e-14)


def test_batch_independence_of_fixed_points():
    # An initially cold point should be bitwise reproducible when adjacent
    # elements compress and require more nonlinear iterations than it does.
    g, Q, v, w, coeff, sign = _sample(32)
    data = (g, Q, v, w, coeff, sign)
    state = evaluate(*data)
    scalar = [evaluate(*row) for row in zip(*data)]
    for batch, individual in zip(state, zip(*scalar)):
        np.testing.assert_array_equal(batch, np.stack(individual))
    p = state.p
    args = (g, Q, p, w, coeff, sign)
    separate = np.stack([velocity(*row) for row in zip(*args)])
    np.testing.assert_array_equal(velocity(*args), separate)
    # Mesh initialization computes the roundoff baseline through the
    # integrated-momentum API. It must match the direct pointwise solve.
    np.testing.assert_array_equal(invert(g, p, *mass_terms(g, Q, w, coeff, sign)), separate)


@pytest.mark.parametrize("sign", [-1., 1.])
def test_flat_rest_and_uniform_boost(sign):
    g = np.diag([-1., 1., 1., 1.])
    v = np.array([0., 0., .5])
    gamma = 1./np.sqrt(.75)
    Q = np.diag([1., -1., 1./gamma])
    args = (1., [0., 0., 0.], sign)
    state = evaluate(g, Q, v, *args)
    assert_allclose(state.L, -sign*12./gamma)
    assert_allclose(state.dQ, np.zeros((3, 3)), atol=2.e-14)
    assert_allclose(state.p, sign*12.*gamma*v)
    U = np.r_[1., v]
    assert_allclose(2.*state.dg, sign*12.*gamma*np.outer(U, U), atol=1.e-14)
    assert_allclose(velocity(g, Q, state.p, *args), v, atol=1.e-15)
    # Swapping reference orientation changes only the matching flux column.
    g, Q, v, w, c, sign = (x[0] for x in _sample(1))
    flip = np.diag([-1., 1., 1.])
    a = evaluate(g, Q, v, w, c, sign)
    b = evaluate(g, Q @ flip, v, w, c, sign)
    assert_allclose(a.dQ @ flip, b.dQ, atol=1.e-14)
    for key in ("L", "p", "dg"):
        assert_allclose(getattr(a, key), getattr(b, key), atol=1.e-14)


def test_zero_corner_and_invalid_inputs():
    g = np.diag([-1., 1., 1., 1.])
    Q, v = np.eye(3), np.zeros(3)
    for value in evaluate(g, Q, v, 0., v, 1.):
        assert np.all(value == 0.)
    with pytest.raises(ValueError, match="zero weight"):
        velocity(g, Q, v, 0., v, 1.)
    with pytest.raises(ValueError, match="timelike"):
        evaluate(g, Q, [1., 0., 0.], 1., v, 1.)
    with pytest.raises(ValueError, match="singular"):
        evaluate(g, np.zeros((3, 3)), v, 1., v, 1.)
    with pytest.raises(ValueError, match="spatial"):
        evaluate(-g, Q, v, 1., v, 1.)
    with pytest.raises(ValueError, match="stiffness"):
        evaluate(g, Q, v, 1., [-3., 0., 0.], 1.)
