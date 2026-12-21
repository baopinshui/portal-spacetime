"""Mixed trace for the first material prism.

The z trace is the stationary coordinate of the discrete action. Both
horizontal coordinates have their own canonical pair (s, pi) per label.
The relative displacement s = face_xy - D0_xy is measured on each body
separately. Contact still exerts the full, oblique, frictionless normal.

In an endpoint grid the nearest label is h from the face. Integrating
a linear depth variation of velocity on [0,2h] has variance 1/3 when
the value at h is the mean and the surface increment is unity. The
two positive quadrature weights 1/4 and 3/4 reproduce both moments
when surface_quadrature is enabled. Earlier checkpoints used points
at h/4 and 5h/4 with a smaller variance of 3/16.
For the nonlinear law split the Hamiltonian, preserving its exact
energy and derivatives for finite momenta. Both parts use the same
metric and deformation at the quadrature label. This is a subcell
inertia discretization, not an added physical membrane.
"""
import numpy as np
from numba import njit

if __package__:
    from . import impact_contact as ct, impact_material as mat, impact_bond, impact_projection, impact_sparse
else:
    import impact_contact as ct, impact_material as mat, impact_bond, impact_projection, impact_sparse


_B = .25


def jump_scale(m):
    """Canonical factor b*(P_A-P)/pi, also sdot/(v_A-v_B) in-plane.

    A surface quadrature point has v_A = v_mean + sdot in the plane.
    With b=1/4 the second point lies at 4h/3 and has v_B = v_mean-sdot/3.
    This fixes the momenta by invariance of the canonical one-form.
    """
    return 1.-_B if getattr(m.mesh, 'surface_quadrature', False) else 1.


def seed(face, D):
    """Use the actual equilibrated face, never an RK stage predictor."""
    s = face[..., :2] - D[..., 0, :2]
    return s, np.zeros_like(s)


def _split(P, pi, scale=1.):
    a, b = P.copy(), P.copy()
    a[..., :2] += (scale/_B)*pi
    b[..., :2] -= pi if scale == 1.-_B else pi / (1. - _B)
    return a, b


def _mean(a, b):
    return b + _B * (a - b)


def _normal(g, q, P, pi, w, c, sign, r, scale=1.):
    mass = mat.mass_terms(g, q, w, c, sign)

    def one(p):
        v = mat.invert(g, p, *mass)
        return ct.tangent(g, q, v, w, c, sign, r)

    if not pi.any():
        l, K = one(P)
        return l, K[:, 2, 2]
    a, b = _split(P, pi, scale)
    la, A = one(a)
    lb, B = one(b)
    return _mean(la, lb), _mean(A[:, 2, 2], B[:, 2, 2])


def normal(x, base, g, Q, P, w, c, sign, vol, r, force0, top, y, pi,
           *, iterations=192, jump_factor=1.):
    """Stationary vertical coordinate with two dynamical horizontal ones.

    Barycentric weights are constant in this solve. Only the multipliers
    of vertical inequalities enter the stationary equation. The other
    two components of the full normal accelerate s and the cell centroid.
    """
    y = y.copy()
    ids, weights, _, _ = ct.overlay(x + y, top)
    hint = None
    d = np.zeros_like(y)
    for it in range(iterations):
        q = Q + mat._outer(y, r)
        iq, det = mat._inverse(q)
        if not np.all(det * base > 0.):
            raise ArithmeticError('inverted surface volume')
        l, K = _normal(g, q, P, pi, w, c, sign, r, jump_factor)
        if not np.all(K > 0.):
            raise ArithmeticError('nonpositive axial stiffness')
        d[:, 2] = (l[:, 2] - force0[:, 2]) / K
        gap = np.einsum('ij,ij->i', weights, (x[:, 2] + y[:, 2])[ids])
        lam, err = impact_sparse.project(d[:, 2], 1. / (K * vol), ids, weights, gap, hint)
        change = abs(d).max()
        loaded = lam > 0.
        hint = loaded
        if change < 3.e-14 and err < 1.e-13:
            # Re-evaluate the actual, tilted contact normals on the current
            # geometry, and audit both positive and negative active gaps.
            nn, ww, nnorm, gaps = ct.overlay(x + y, top)
            if not np.array_equal(nn, ids) or not np.array_equal(ww, weights):
                raise ArithmeticError('horizontal support changed during normal solve')
            penetration = gaps.min(initial=0.)
            contact_error = abs(gaps[loaded]).max(initial=0.)
            reaction = tuple(a[loaded] for a in (nn, ww, nnorm, lam))
            points, arms, direction, pressure = reaction
            forces = np.zeros_like(y)
            np.add.at(forces, points, arms[..., None] * (direction * pressure[:, None])[:, None])
            traction = forces / vol[:, None]
            z = l[:, 2] - force0[:, 2] + traction[:, 2]
            scale = w * abs(r).max(axis=1) + abs(l[:, 2] - force0[:, 2]) + abs(traction[:, 2])
            balance = abs(z / K).max()
            relative = (abs(z) / scale).max()
            if (balance < 1.e-13 and relative < 5.e-10 and
                    penetration >= -1.e-13 and contact_error < 1.e-13):
                dpi = sign[:, None] * (l[:, :2] - force0[:, :2] + traction[:, :2])
                return y, dict(update=change, dual_error=err, zforce=pressure.sum(),
                               reaction=reaction, active=len(points), gap=penetration,
                               iterations=it+1, force_error=balance, relative_force=relative,
                               contact_error=contact_error, dpi=dpi, stiffness=K)
        slope = (mat._mv(iq.swapaxes(-1, -2), r)[:, 2] * d[:, 2]).min()
        if slope <= -1.:
            d *= -.5 / slope
        y += d
    raise ArithmeticError(f'axial contact not equilibrated after {iterations} iterations')


def surface(m, t, g, Q, P, guess, D, slip, pi):
    x = (m.xface + t * m.v0[..., 0, :]).reshape(-1, 3)
    face = guess.copy()
    face[..., :2] = D[..., 0, :2] + slip
    checks = []
    for j, sign in enumerate((1., -1.)):
        y, result = normal(
            x, m.orientation[..., 0].ravel(), g[j, ..., 0, :, :].reshape(-1, 4, 4),
            Q[j, ..., 0, :, :].reshape(-1, 3, 3), P[j, ..., 0, :].reshape(-1, 3),
            m.w[..., 0].ravel(), m.c[..., 0, :].reshape(-1, 3), np.full(len(x), sign),
            m.vol[..., 0].ravel(), m.face_r.reshape(-1, 3), m.f0[j].reshape(-1, 3),
            m.top, face[j].reshape(-1, 3), pi[j].reshape(-1, 2),
            jump_factor=jump_scale(m))
        face[j] = y.reshape(face[j].shape)
        checks.append(result)
    return face, checks


class NoCommonGraph(ArithmeticError):
    """Projection is singular even if the material surface is regular."""


def _wall_coordinates(sides, tri, angle):
    """Find a common oriented graph without moving a physical vertex."""
    points = sides.reshape(2, -1, 3)
    A, B, C = points[:, tri, :].transpose(2, 0, 1, 3)
    u, v = B-A, C-A
    # Project along the horizontal axis cos(theta)*x + sin(theta)*z.
    # Signed triangle area is linear in these two coefficients.
    X = u[..., 0]*v[..., 1] - u[..., 1]*v[..., 0]
    Z = u[..., 2]*v[..., 1] - u[..., 1]*v[..., 2]
    for area in (X, Z):
        area[:, len(tri)//2:] *= -1.
        area[1] *= -1.
    a, b = np.cos(angle), np.sin(angle)
    if not np.all(a*X+b*Z > 0.):
        # In q=sin/(cos+sin), require X+q*(Z-X)>0 for every triangle.
        # This changes only the viewing direction of the independent audit.
        d = Z-X
        inc, dec = d > 0., d < 0.
        lo = (-X[inc]/d[inc]).max(initial=0.)
        hi = (-X[dec]/d[dec]).min(initial=1.)
        if not lo < hi or np.any((d == 0.) & (X <= 0.)):
            raise NoCommonGraph('no common oblique graph for the material faces')
        q = .5*(lo+hi)
        n = np.hypot(1.-q, q)
        a, b = (1.-q)/n, q/n
        if not np.all(a*X+b*Z > 0.):
            raise NoCommonGraph('unresolved orientation in surface check')
    if b==0.:return points.reshape(-1,3)
    rotation = np.array([[a, 0., -b], [0., 1., 0.], [b, 0., a]])
    return points.reshape(-1, 3) @ rotation


def wall_gap(m, t, D, face, angle=np.pi/6):
    """Independent rotated reconstruction including the two throat rims.

    At tangency the outer surfaces have radial boundaries p=0. Look
    obliquely at the full triangulated first-to-last depth strips and
    the loaded caps. A single graph test suffices when both maps retain
    their projected orientation. Outside this chart the test has no
    interpretation as a side-wall check.
    """
    if not m.mesh.tangent:
        raise ValueError('the rotated wall check is for the tangent throat')
    cap = m.xface + t*m.v0[..., 0, :] + face
    wall = m.x[:, 0] + t*m.v0[:, 0] + D[:, :, 0]
    ext = np.concatenate((wall.swapaxes(2, 3)[:, :, ::-1], cap), axis=2)
    top = ct.topology(*ext.shape[2:4])
    worst = np.zeros(len(ext))
    for j, sides in enumerate(ext):
        points = _wall_coordinates(sides, top[0], angle)
        worst[j] = ct.overlay(points, top)[3].min(initial=0.)
    return worst


def matter(m, g, Q, P, pi, checks):
    """Hamiltonian derivatives, weighted stress and transverse rates.

    Add dpi to force[...,0,:2] as well as to the relative momentum RHS.
    The canonical momentum P is the total per reference volume. Internal
    pi cancels exactly in that total. H includes relative kinetic energy.
    """
    v, a, H, jump = _constitutive(m, g, Q, P, pi)
    for check, delta in zip(checks, jump):
        check['jump'] = delta
    dpi = np.stack([d['dpi'] for d in checks]).reshape(pi.shape)
    return v, a, H, jump_scale(m)*jump[..., :2], dpi


def constitutive(m, g, Q, P, pi):
    """Return centroid velocity, averaged state, Hamiltonian and slip rate."""
    v, a, H, jump = _constitutive(m, g, Q, P, pi)
    return v, a, H, jump_scale(m)*jump[..., :2]


def _constitutive(m, g, Q, P, pi):
    v = mat.velocity(g, Q, P, m.w, m.c, m.sgn) - m.vround
    a = mat.evaluate(g, Q, v, m.w, m.c, m.sgn)
    H = mat._dot(P, v) - a.L
    if not pi.any():
        return v, a, H, np.zeros_like(P[..., 0, :])
    G = g[..., 0, :, :]
    args = m.w[..., 0], m.c[..., 0, :], m.sgn[..., 0]
    q = Q[..., 0, :, :]
    A, B = _split(P[..., 0, :], pi, jump_scale(m))
    vA = mat.velocity(G, q, A, *args) - m.vround[..., 0, :]
    vB = mat.velocity(G, q, B, *args) - m.vround[..., 0, :]
    fA = mat.evaluate(G, q, vA, *args)
    fB = mat.evaluate(G, q, vB, *args)
    v[..., 0, :] = _mean(vA, vB)
    H[..., 0] = _mean(mat._dot(A, vA) - fA.L, mat._dot(B, vB) - fB.L)
    a.L[..., 0] = _mean(fA.L, fB.L)
    a.p[..., 0, :] = _mean(fA.p, fB.p)
    a.dQ[..., 0, :, :] = _mean(fA.dQ, fB.dQ)
    a.dg[..., 0, :, :] = _mean(fA.dg, fB.dg)
    return v, a, H, vA - vB


@njit
def _paths(path, buf, center, front, reaction, origin, h):
    for j in range(len(center)):
        path(buf, center[j], front[j], reaction[j], 1., origin, h)


def return_flux(collision, t, face, xyz, g, pi, checks, stats=None, *, basis=None):
    """Unsymmetrized correction for the mixed trace, to add to raw_add.

    The force dpi per volume was applied at the geometric surface by the
    original material and contact paths. The centroid equation receives
    that force at the first quadrature point. Send -dpi from the centroid
    to the surface. Both path kernels subtract the starting virial, so
    restore -dpi (x) (front-center) at the centroid. The split Hamiltonian
    contributes a covariance jump_scale*pi (x) (vA-vB) to the
    direct stress. It does not advect the total P at centroid velocity.

    The bond assembler symmetrizes this result *after* adding the other
    fluxes. The antisymmetric part is retained here for torque diagnostics.
    On a flat commuting grid the directed result has exactly the specified
    linear momentum divergence. Its symmetric part preserves the integrated
    torque of the grid. The local difference is the divergence of the skew,
    including the relative angular momentum of the two transverse modes.
    In a curved metric, raise both covectors at the quadrature point, as
    in impact_bond. This is not parallel transport along the path.
    """
    m = collision.material
    h = m.mesh.dx
    matched = collision.config.get('commuting', False)
    path = impact_projection.path if matched else impact_bond._path
    center = xyz[..., 0, :]
    front = m.xface + t*m.v0[..., 0, :] + face
    jump = np.stack([d['jump'] for d in checks])
    dpi = np.stack([d['dpi'] for d in checks]).reshape(pi.shape)
    scale = m.vol[..., 0, None] / (m.pair.h**2*h**3)
    inv = mat._inverse(g[..., 0, 1:, 1:], True)[0]
    # A tilted contact graph represents its two covectors in the columns
    # of basis. Both the deposition paths and spatial metric remain physical.
    inv = inv[..., :, :2] if basis is None else inv @ basis
    F = -mat._mv(inv, dpi)*scale
    A = -mat._mv(inv, pi)*scale
    virial = mat._outer(F, front-center)
    covariance = jump_scale(m)*mat._outer(A, jump)
    terms = virial + covariance
    pack = lambda x: np.ascontiguousarray(x).reshape(-1, 3)
    x = pack(center)
    raw = np.zeros(collision.xyz.shape[:3] + (3, 3))
    _paths(path, raw, x, pack(front), pack(F), collision.origin, h)
    if matched:
        raw = impact_projection.symmetric(raw)
    point = np.zeros((len(x), 4, 4))
    point[:, 1:, 1:] = terms.reshape(-1, 3, 3)
    grid = np.zeros(collision.xyz.shape[:3] + (4, 4))
    collision.scatter(grid, x, h, collision.origin, point)
    raw += grid[..., 1:, 1:]
    if stats is not None:
        moment = h**3*raw.sum((0, 1, 2))
        i, j = [2, 0, 1], [1, 2, 0]
        skew = .5*(raw - raw.swapaxes(-1, -2))
        stats.update(virial_peak=float(abs(virial).max()),
                     covariance_peak=float(abs(covariance).max()),
                     skew_peak=float(abs(skew).max()),
                     directed_torque=(moment[i, j]-moment[j, i]).tolist(),
                     stress_integral=moment.tolist())
    return raw
