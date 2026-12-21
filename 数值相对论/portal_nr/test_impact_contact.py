"""Contact graph, canonical tangent and unilateral trace tests in SI lengths."""
from types import SimpleNamespace
from pathlib import Path
import numpy as np
import pytest
from numpy.testing import assert_allclose

if __package__:
    from . import impact_contact as ct, impact_material as mat
else:
    import impact_contact as ct, impact_material as mat


def _rect(x, y, z):
    a, b = np.meshgrid(x, y, indexing="ij")
    return np.stack((a, b, z(a, b)), axis=-1).reshape(-1, 3)


def _forces(x, reaction):
    ids, weights, normals, lam = reaction
    force = np.zeros_like(x)
    np.add.at(force, ids, weights[..., None]*normals[:, None, :]*lam[:, None, None])
    return force


def _exhaustive(x, top):
    """Independent unindexed pair oracle, enumerated in original row order."""
    tri, edges = top
    n = len(x)//2
    parts = []

    def determinant(a, b):
        return a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]

    def normals(u, v, det):
        return np.column_stack(((u[:, 1]*v[:, 2]-u[:, 2]*v[:, 1])/det,
                                (u[:, 2]*v[:, 0]-u[:, 0]*v[:, 2])/det,
                                np.ones(len(det))))

    def boxes(vertices):
        xy = x[vertices, :2]
        return xy.min(1), xy.max(1)

    for side in (0, 1):
        triangles = tri+(1-side)*n
        lo, hi = boxes(triangles)
        vertices = x[side*n:(side+1)*n, :2]
        # Vectorized exhaustive x and y comparisons, independent of bins.
        row, col = np.where((vertices[:, 0, None] >= lo[:, 0]-1.e-14) &
                            (vertices[:, 0, None] <= hi[:, 0]+1.e-14) &
                            (vertices[:, 1, None] >= lo[:, 1]-1.e-14) &
                            (vertices[:, 1, None] <= hi[:, 1]+1.e-14))
        ids = np.column_stack((row+side*n, triangles[col]))
        pt, a, b, c = x[ids].transpose(1, 0, 2)
        u, v = b-a, c-a
        d = determinant(u, v)
        p, q = determinant(pt-a, v)/d, determinant(u, pt-a)/d
        keep = (p >= -1.e-11) & (q >= -1.e-11) & (1.-p-q >= -1.e-11)
        direction = 1.-2.*side
        arms = direction*np.column_stack((-np.ones(len(p)), 1.-p-q, p, q))
        gap = direction*(a[:, 2]-pt[:, 2]+p*u[:, 2]+q*v[:, 2])
        parts.append(tuple(z[keep] for z in (ids, arms, normals(u, v, d), gap)))

    lo, hi = boxes(edges)
    start, end = boxes(edges+n)
    row, col = np.where((lo[:, 0, None] <= end[:, 0]) & (hi[:, 0, None] >= start[:, 0]) &
                        (lo[:, 1, None] <= end[:, 1]) & (hi[:, 1, None] >= start[:, 1]))
    ids = np.column_stack((edges[row], edges[col]+n))
    a, b, c, e = x[ids].transpose(1, 0, 2)
    u, v = b-a, e-c
    d = determinant(u, v)
    use = d != 0.
    ids, a, c, u, v, d = (z[use] for z in (ids, a, c, u, v, d))
    p, q = determinant(c-a, v)/d, determinant(c-a, u)/d
    keep = (p > 1.e-11) & (q > 1.e-11) & (1.-p > 1.e-11) & (1.-q > 1.e-11)
    arms = np.column_stack((p-1., -p, 1.-q, q))
    gap = c[:, 2]-a[:, 2]+q*v[:, 2]-p*u[:, 2]
    parts.append(tuple(z[keep] for z in (ids, arms, normals(u, v, d), gap)))
    return tuple(np.concatenate(rows) for rows in zip(*parts))


@pytest.mark.parametrize("shape,mode", [
    ((3, 3), "jitter"), ((8, 11), "jitter"), ((16, 23), "permuted"),
    ((24, 32), "jitter"), ((9, 13), "touching"), ((12, 15), "epsilon"),
    ((2, 80), "slender"), ((10, 14), "separated")])
def test_order_and_bits_against_exhaustive_pairs(shape, mode):
    a, b = shape
    top = ct.topology(a, b)
    x = _rect(np.arange(a)*.004, np.arange(b)*.006, lambda x, y: .12*x*y)
    rng = np.random.default_rng(734)
    y = x.copy()
    if mode in ("jitter", "permuted"):
        x += rng.normal(size=x.shape)*.00016
        y += rng.normal(size=y.shape)*.00016
        y[:, :2] = y[:, :2] @ np.array([[.63, -.58], [.44, .83]])
        if mode == "permuted":
            top = tuple(np.ascontiguousarray(rng.permutation(t)) for t in top)
    elif mode == "epsilon":
        # Test the exact original tolerance on coincident grid boundaries.
        y[::2, 0] += 9.e-15
        y[1::2, 1] -= 1.1e-14
    elif mode == "slender":
        # Long edges cover many cells. Limit the number of broad-phase
        # links without deleting any of the exact intersections.
        x[:, 0] *= 1.e5
        y[:, 0] *= 1.e5
        y[:, 1] += .001
    elif mode == "separated":
        y[:, 1] += 1.
    xy = np.vstack((x, y))
    reference = _exhaustive(xy, top)
    actual = ct.overlay(xy, top)
    for expected, result in zip(reference, actual):
        assert expected.shape == result.shape
        assert expected.tobytes() == result.tobytes()
    for cells, pad in zip(top, (1.e-14, 0.)):
        _, _, members = ct._index(xy, cells, len(x), pad)
        assert len(members) <= 8*len(cells)


def test_edge_crossings_without_contained_vertices():
    # The two rectangles cross but all eight vertices are outside the other.
    a = _rect([-1.1, 1.3], [-.2, .3], lambda x, y: -.1+.08*x-.06*y)
    b = _rect([-.14, .16], [-1.7, 1.2], lambda x, y: .18-.03*x+.02*y)
    x = np.vstack((a, b))
    top = ct.topology(2, 2)
    ids, arms, normals, gap = ct.overlay(x, top)
    assert len(gap) >= 4
    assert_allclose(gap.min(), .28-.11*.16-.08*.2, atol=1.e-15)
    assert np.all(ids[:, :2] < 4) and np.all(ids[:, 2:] >= 4)
    assert_allclose(np.einsum("ij,ijk->ik", arms, x[ids]),
                    gap[:, None]*np.array([0., 0., 1.]), atol=1.e-15)
    for k in [0, 2]:
        edge = x[ids[:, k+1]] - x[ids[:, k]]
        assert_allclose((normals*edge).sum(-1), 0., atol=1.e-15)
    # Differentiate the true moving intersection, including its two arms.
    d = np.random.default_rng(152).normal(size=x.shape)
    plus, minus = (ct.overlay(x+h*d, top) for h in (1.e-6, -1.e-6))
    assert np.array_equal(plus[0], minus[0])
    assert_allclose((plus[3]-minus[3])/2.e-6,
                    np.einsum("ij,ijk,ik->i", arms, d[ids], normals), atol=2.e-10)


def test_vertex_on_tilted_triangle_and_action_reaction():
    f = lambda x, y: .1*x-.25*y
    a = _rect([-.2, .2], [-.3, .1], f)
    b = _rect([-1., 1.], [-1., 1.], f)
    x = np.vstack((a, b))
    ids, arms, n, gap = ct.overlay(x, ct.topology(2, 2))
    inside = np.sum(ids < 4, axis=1) == 1
    assert inside.sum() == 4
    assert_allclose(gap, 0., atol=1.e-15)
    assert_allclose(n[inside], np.tile([-.1, .25, 1.], (4, 1)), atol=1.e-15)
    assert np.all(arms[inside, 0] == -1.)
    assert_allclose(arms.sum(-1), 0., atol=1.e-15)
    force = _forces(x, (ids, arms, n, np.linspace(.5, 1., len(gap))))
    assert_allclose(force.sum(0), 0., atol=2.e-15)
    assert_allclose(np.cross(x, force).sum(0), 0., atol=2.e-15)


def test_tangent_at_fixed_canonical_momentum():
    rng = np.random.default_rng(115)
    n = 24
    g = np.tile(np.diag([-1., 1., 1., 1.]), (n, 1, 1))
    g[:, 0, 1:] = g[:, 1:, 0] = rng.uniform(-.4, .4, size=(n, 3))
    g[:, 1:, 1:] += np.diag([.12, .05, -.08])
    Q = np.eye(3)+rng.normal(size=(n, 3, 3))*.1
    Q[::2, :, 2] *= -1.
    v = rng.uniform(-.23, .23, size=(n, 3))
    s = np.where(np.arange(n) % 4 < 2, 1., -1.)
    w = rng.uniform(.01, 1., n)
    c = rng.uniform(-.4, .4, size=(n, 3))*w[:, None]
    r = rng.uniform(-1., 1., size=(n, 3))
    a = mat.evaluate(g, Q, v, w, c, s)
    force, K = ct.tangent(g, Q, v, w, c, s, r)
    assert_allclose(force, s[:, None]*np.einsum("nij,nj->ni", a.dQ, r), atol=1.e-14)
    assert_allclose(K, K.swapaxes(-1, -2), atol=1.e-14)
    assert (np.linalg.eigvalsh(K) > 0.).all()
    for i in range(3):
        def forces(h):
            q = Q+h*np.eye(3)[i, :, None]*r[:, None, :]
            vel = mat.velocity(g, q, a.p, w, c, s)
            result = mat.evaluate(g, q, vel, w, c, s)
            return s[:, None]*np.einsum("nij,nj->ni", result.dQ, r)
        h = 1.e-4
        derivative = (forces(-2*h)-8.*forces(-h)+8.*forces(h)-forces(2*h))/(12.*h)
        assert_allclose(derivative, -K[..., i], atol=2.e-10, rtol=5.e-10)


def test_dual_active_set_known_solutions():
    rng = np.random.default_rng(71)
    for _ in range(24):
        A = rng.normal(size=(16, 22))
        A /= np.linalg.norm(A, axis=1, keepdims=True)
        M = A @ A.T
        expected = rng.uniform(.15, 1., 16)*(rng.random(16) > .45)
        gaps = (expected == 0.)*rng.uniform(.1, .9, 16)
        b = gaps-M @ expected
        f = ct._dual(M, b, rng.uniform(.1, 5., 16))
        assert_allclose(f, expected, atol=1.e-13)
        assert_allclose(f*(M @ f+b), 0., atol=1.e-13)


def test_projection_slip_and_anisotropic_compliance():
    plane = _rect([0., 1., 2.], [0., 1.], lambda x, y: .2*x-.15*y)
    n = np.array([-.2, .15, 1.])
    x = np.vstack((plane, plane))
    graph = ct.overlay(x, ct.topology(3, 2))
    A = np.array([[.8, .1, .15], [.1, .9, -.3], [.15, -.3, .7]])
    B = np.diag([.6, .4, .3])
    S = np.repeat([A, B], len(plane), axis=0)
    slip = np.array([.3, -.4, .12])
    assert abs(slip @ n) < 1.e-15
    free = np.repeat([slip+.01*n, -slip-.02*n], len(plane), axis=0)
    d = free.copy()
    lam, err = ct.project(x, d, S, graph)
    assert err < 1.e-13 and np.all(lam >= 0.)
    pressure = .03*(n @ n)/(n @ (A+B) @ n)
    expected = np.repeat([-pressure*n, pressure*n], len(plane), axis=0)
    assert_allclose(d-free, np.einsum("nij,nj->ni", S, expected), atol=1.e-14)
    forces = _forces(x, (*graph[:3], lam))
    assert_allclose(forces, expected, atol=1.e-14)
    assert_allclose((forces*d).sum(), 0., atol=1.e-14)
    opening = -free
    lam, err = ct.project(x, opening, S, graph)
    assert not lam.any() and err == 0.
    assert np.array_equal(opening, -free)


def _plates(sign=1., sliding=False):
    """Cold equal patches, h=1.5 mm, pitch=4 mm, speed 0.5."""
    coords = np.arange(3)*.004
    one = _rect(coords, coords, lambda x, y: 0.*x)
    x = np.vstack((one, one))
    n = len(x)
    side = np.repeat([1., -1.], n//2)
    Q = np.tile(np.diag([1., 1., -1.]), (n, 1, 1))
    axis = 0 if sliding else 2
    Q[:, axis, axis] *= np.sqrt(.75)
    g = np.tile(np.diag([-1., 1., 1., 1.]), (n, 1, 1))
    v = np.zeros_like(x)
    v[:, axis] = .5*side
    sgn, w, coeff = np.full(n, sign), np.ones(n), np.zeros_like(x)
    vol = np.full(n, .0015*.004**2)
    r = np.zeros_like(x)
    r[:, 2] = -side/.0015
    p = mat.evaluate(g, Q, v, w, coeff, sgn).p
    l0 = ct.tangent(g, Q, v, w, coeff, sgn, r)[0]
    args = (-np.ones(n), g, Q, p, w, coeff, sgn, vol, r, l0, ct.topology(3, 3))
    return x, args


def _position(x, overlap, shift=0.):
    out = x.copy()
    out[:len(x)//2, 2] += overlap/2
    out[len(x)//2:, 2] -= overlap/2
    out[len(x)//2:, 0] += shift
    return out


def _verify(x, args, y, diag):
    base, g, Q, p, w, c, s, vol, r, force0, top = args
    q = Q + y[:, :, None]*r[:, None, :]
    assert np.all(base*np.linalg.det(q) > 0.)
    v = mat.velocity(g, q, p, w, c, s)
    a = mat.evaluate(g, q, v, w, c, s)
    internal = (s[:, None]*np.einsum("nij,nj->ni", a.dQ, r)-force0)*vol[:, None]
    external = _forces(x+y, diag["reaction"])
    assert_allclose(external+internal, 0., atol=1.e-13)
    assert_allclose(external.sum(0), 0., atol=1.e-15)
    assert_allclose(np.cross(x+y, external).sum(0), 0., atol=1.e-15)
    assert ct.overlay(x+y, top)[-1].min(initial=0.) >= -1.e-13
    assert diag["update"] < 3.e-14
    assert diag["contact_error"] < 1.e-13 and diag["force_error"] < 1.e-13
    assert np.all(diag["reaction"][-1] > 0.)
    return v, external


@pytest.mark.parametrize("sign", [-1., 1.])
@pytest.mark.parametrize("sliding", [False, True])
def test_pressure_slide_release_and_recontact(sign, sliding):
    x, args = _plates(sign, sliding)
    initial = np.zeros_like(x)
    previous = None
    for overlap, shift in [(-.0001, 0.), (.0004, 0.), (-.0001, .001),
                           (.0004, 0.), (.0004, .03)]:
        points = _position(x, overlap, shift)
        y, diag = ct.solve(points, *args, initial)
        v, force = _verify(points, args, y, diag)
        initial = y
        if overlap < 0. or shift > .01:
            assert diag["active"] == 0 and diag["zforce"] == 0.
            assert_allclose(y, 0., atol=3.e-14)
        else:
            assert diag["zforce"] > 0.
            assert_allclose(y[:, :2], 0., atol=1.e-15)
            assert_allclose((points+y)[:, 2], 0., atol=1.e-14)
            assert_allclose(force[:, :2], 0., atol=1.e-15)
            if sliding:
                assert v[0, 0] > .1 and v[-1, 0] < -.1
            else:
                # Independent principal-direction law P=3(n^2-1).
                stretch = np.sqrt(.75) - .5*overlap/.0015
                pressure = 3.*((1.-v[0, 2]**2)/stretch**2-1.)
                assert_allclose(diag["zforce"], 9*.004**2*pressure, rtol=2.e-11)
            if previous is not None:
                assert_allclose(diag["zforce"], previous, rtol=2.e-11)
            previous = diag["zforce"]


@pytest.mark.parametrize("overlap,shift", [(.0007, .002), (.0012, .002), (.0012, .0033)])
def test_strong_slide_guard(overlap, shift):
    x, args = _plates()
    x = _position(x, overlap, shift)
    with pytest.raises(ArithmeticError, match="contact equilibrium"):
        ct.solve(x, *args, np.zeros_like(x), iterations=2)
    y, diag = ct.solve(x, *args, np.zeros_like(x))
    _verify(x, args, y, diag)
    print("shifted plates", overlap, shift, diag["iterations"], diag["gap"],
          diag["relative_force"])


def test_no_cross_phase_impulse():
    x, args = _plates()
    args[6][len(x)//2:] = -1.
    with pytest.raises(ValueError, match="unlike"):
        ct.solve(x, *args, np.zeros_like(x))


def _projected_curvature(xx, reaction, stiffness):
    """Second variation of the fixed-p energy on loaded contact tangents.

    If P is the inverse of the projected two spanning edges, the barycentric
    and normal variations give -H_gap = D.T @ C + C.T @ D. Use the exact
    geometric Hessian here, independently of the projected Newton solver.
    """
    ids, w, normals, lam = reaction
    edge = (ids < len(xx)//2).sum(axis=1) == 2
    spans = np.array([[[0., -1., 1., 0.], [0., -1., 0., 1.]],
                      [[-1., 1., 0., 0.], [0., 0., -1., 1.]]])[edge.astype(int)]
    P = np.linalg.inv((spans @ xx[ids, :2]).swapaxes(-1, -2))
    directions = np.zeros((len(ids), 2, 3))
    directions[:, :, :2] = P
    D = (spans[..., None]*normals[:, None, None, :]).reshape(-1, 2, 12)
    C = (w[:, None, :, None]*directions[:, :, None, :]).reshape(-1, 2, 12)
    H = D.swapaxes(-1, -2) @ C
    geometry = lam[:, None, None]*(H + H.swapaxes(-1, -2))
    active, index = np.unique(ids, return_inverse=True)
    nodes = np.arange(3*len(active)).reshape(-1, 3)
    dofs = nodes[index].reshape(-1, 12)
    A = np.zeros((nodes.size, nodes.size))
    A[nodes[:, :, None], nodes[:, None, :]] = stiffness[active]
    B = A.copy()
    np.add.at(B, (dofs[:, :, None], dofs[:, None, :]), geometry)
    J = np.zeros((len(ids), nodes.size))
    J[np.arange(len(ids))[:, None], dofs] = (w[..., None]*normals[:, None, :]).reshape(-1, 12)
    _, values, rows = np.linalg.svd(J, full_matrices=True)
    assert values[-1] > 1.e-12*values[0]
    basis = rows[len(ids):]
    L = np.linalg.cholesky(basis @ A @ basis.T)
    Y = np.linalg.solve(L, basis)
    return np.linalg.eigvalsh(Y @ B @ Y.T)


def test_dense_cusp_equilibrium():
    """Read only the saved algebraic failure, never advance the spacetime."""
    file = Path(__file__).parent/'logs/common/central_dense/algebra.npz'
    if not file.exists():
        pytest.skip('local central contact fixture unavailable')
    with np.load(file, allow_pickle=False) as data:
        fields = ('x', 'base', 'g', 'Q', 'p', 'w', 'c', 'sgn', 'vol', 'r', 'force0')
        x, base, g, Q, p, w, c, sign, vol, r, f0 = (data[key] for key in fields)
        initial, top = data['initial'], (data['tri'], data['edges'])
    args = (base, g, Q, p, w, c, sign, vol, r, f0, top)
    y, result = ct.solve(x, *args, initial)
    v, _ = _verify(x, args, y, result)
    assert result['relative_force'] < 5.e-10
    q = Q + y[:, :, None]*r[:, None, :]
    _, K = ct.tangent(g, q, v, w, c, sign, r)
    curvature = _projected_curvature(x+y, result['reaction'], K*vol[:, None, None])
    print("dense cusp", result['iterations'], result['active'], result['gap'],
          result['relative_force'], "curvature", curvature[[0, -1]])
    assert curvature[0] > 0.


def test_surface_flux_virtual_work():
    # Integrate the line stress against grad(phi) for a quadratic phi.
    # The result must be the work of the four vertex forces on phi.
    x = np.array([[.1, .2, 0.], [0., 0., 0.], [.5, 0., 0.], [0., .5, 0.]])
    ids = np.array([[0, 1, 2, 3]])
    weights = np.array([[-1., .4, .2, .4]])
    reaction = (ids, weights, np.array([[0., 0., 1.]]), np.array([1.2]))
    m = SimpleNamespace(mesh=SimpleNamespace(dx=.1), xface=x, v0=np.zeros((4, 1, 3)),
                        pair=SimpleNamespace(h=.2))
    c = SimpleNamespace(material=m, xyz=np.empty((12, 12, 12, 3)), origin=np.full(3, -.3))
    mesh = c.origin+.1*np.moveaxis(np.indices((12, 12, 12)), 0, -1)
    raw = ct.surface_flux(c, 0., np.zeros((1, 4, 3)), [dict(reaction=reaction)])
    assert_allclose(raw.sum(axis=(0, 1, 2))*.1**3, 0., atol=5.e-14)
    work = .1**3*np.sum(mesh*raw[..., 2, :])
    phi = .5*(x*x).sum(-1)
    assert_allclose(work, phi @ _forces(x, reaction)[:, 2]/.2**2, atol=2.e-13)
