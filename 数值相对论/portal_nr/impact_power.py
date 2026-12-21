"""Differentiate a mixed contact trace at an existing RK stage.

No time perturbation and no repeated nonlinear solve. Use the positive
pressure rows returned by impact_trace and their fixed-support tangent.
The result is the derivative along that branch. At a change of active
set the two one-sided velocities can differ. A zero-pressure point
contributes zero instantaneous power on either branch.
"""
import numpy as np

if __package__:
    from . import impact_material as mat, impact_trace as tr, impact_geometry as geom
    from . import impact_oblique, impact_sparse
else:
    import impact_material as mat, impact_trace as tr, impact_geometry as geom
    import impact_oblique, impact_sparse


def metric_rate(m, t, xyz, dg, ut, v, origin):
    """Material derivative of g at the first label only, both signs."""
    x = xyz[..., 0, :]
    gt = m.gather(ut, x.reshape(-1, 3), m.mesh.dx, origin)[0]
    gt = gt.reshape(x.shape[:-1] + (4, 4))
    gt += np.einsum('...kij,...k->...ij', dg[..., 0, :, :, :], v[..., 0, :])
    for j in range(2):
        for side in (-1, 1):
            gt[:, j] += geom.cold(m.pair, t, x[:, j], side)[1][..., 0, :, :]
    return gt


def _traction_rate(g, dg, Q, dQ, v, dp, w, c, sign, r):
    """Directional derivative of the signed-normalized axial traction.

    E = Qdot Q^-1, n = Q^-T r, K = Q^-T rho Q^-1. Differentiate p
    with respect to z = v+beta, eliminating zdot with its 3x3 Jacobian.
    This includes both the lapse and shift derivatives of the moving g.
    """
    dot, mv, outer = mat._dot, mat._mv, mat._outer
    gamma, gi, beta, a2, F, j, K = mat._material(g, Q, w, c, sign)
    E = dQ @ F
    dK = -K @ E
    dK = dK + dK.swapaxes(-1, -2)
    n = mv(F.swapaxes(-1, -2), r)
    dn = -mv(E.swapaxes(-1, -2), n)
    A = dg[..., 1:, 1:]
    da2 = 2.*dot(beta, dg[..., 0, 1:]) - dot(beta, mv(A, beta)) - dg[..., 0, 0]
    da = da2/a2
    dj = np.trace(E, axis1=-2, axis2=-1) + .5*(np.einsum('...ij,...ij->...', gi, A) + da)
    # da=(alpha^2)'/alpha^2 and dj=j'/j are relative rates.
    z = v + beta
    u = mv(gamma, z)
    s = a2 - dot(z, u)
    root = mat._timelike(s)
    bulk = 3.*w/j
    dust = bulk + 6.*w/root
    d0 = da2 - dot(z, mv(A, z))
    dust0 = -bulk*dj - 3.*w*d0/(s*root)
    rhs = sign[..., None]*dp - dust0[..., None]*u - dust[..., None]*mv(A, z)
    rhs -= (j/a2)[..., None]*(mv(dK, z)+(dj-da)[..., None]*mv(K, z))
    M = (dust[..., None, None]*gamma + (j/a2)[..., None, None]*K +
         (6.*w/(s*root))[..., None, None]*outer(u, u))
    dz = mv(mat._inverse(M, True)[0], rhs)
    ds = d0 - 2.*dot(u, dz)
    H = gi - outer(z, z)/a2[..., None, None]
    dH = -gi @ A @ gi - (outer(dz, z)+outer(z, dz-da[..., None]*z))/a2[..., None, None]
    trace = np.einsum('...ij,...ij->...', K, H)
    dtrace = (np.einsum('...ij,...ij->...', dK, H) +
              np.einsum('...ij,...ij->...', K, dH))
    p = .5*(j*trace-bulk*s)
    dpressure = .5*(j*(dtrace+dj*trace) - bulk*(ds-dj*s))
    Hn = mv(H, n)
    dHn = mv(dH, n) + mv(H, dn)
    axial = dot(dK[..., 2, :], Hn) + dot(K[..., 2, :], dHn+dj[..., None]*Hn)
    return j*axial - dpressure*n[..., 2] - p*dn[..., 2]


def _weight_rate(x, u, ids, weights):
    """Differentiate the two XY coincidence equations at fixed support."""
    points = x[ids, :2]
    rel = -np.einsum('ij,ijk->ik', weights, u[ids, :2])
    edge = (ids < len(x)//2).sum(axis=1) == 2
    # Edge/edge has pairs (0,1) and (2,3). Point/triangle keeps the
    # point's weight fixed and varies vertices 2,3 relative to 1.
    A = np.where(edge[:, None], points[:, 1]-points[:, 0], points[:, 2]-points[:, 1])
    B = points[:, 3] - np.where(edge[:, None], points[:, 2], points[:, 1])
    def det(a, b):
        return a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]
    area = det(A, B)
    if np.any(area == 0.):
        raise ArithmeticError('loaded intersection lost its projected orientation')
    a, b = det(rel, B)/area, det(A, rel)/area
    return np.column_stack((np.where(edge, -a, 0.), np.where(edge, a, -a-b),
                            np.where(edge, -b, a), b))


def _linearize(x, velocity, rhs, K, vol, reaction, sign):
    """Condense the independent stationary vertical coordinates."""
    ids, weights, n, lam = reaction
    vf = velocity.copy()
    if not len(lam):
        vf[:, 2] += rhs/K
        return vf, np.zeros(len(x)), 0., 0.
    dw = _weight_rate(x, velocity, ids, weights)
    z = rhs.copy()
    np.add.at(z, ids, dw*lam[:, None]/vol[ids])
    vf[:, 2] += z/K
    free = np.einsum('ij,ijk,ik->i', weights, vf[ids], n)
    compliance = 1./np.sqrt(K*vol)
    J = weights*compliance[ids]
    scaling = np.linalg.norm(J, axis=1)
    J /= scaling[:, None]
    # Minimum complementary energy velocity correction. The active
    # set of the nonlinear solver is independent in the same metric.
    delta,_ = impact_sparse.equality(ids,J,-free/scaling,len(x))
    vf[:, 2] += compliance*delta
    vn = np.einsum('ij,ijk,ik->i', weights, vf[ids], n)
    power = np.zeros(len(x))
    work = np.einsum('ijk,ik->ij', vf[ids], n)*weights*(sign*lam[:, None])
    np.add.at(power, ids, work)
    return vf, power/vol, float(abs(vn).max()), float(abs(lam*vn).sum())


def rate(m, t, g, gdot, Q, P, dV, f, face, pi, ds, dpi, checks):
    """Return contact power per reference volume, physical face rate and stats.

    Q includes the solved trace. f includes the transverse residual at
    the centroid. dV excludes incoming velocity. checks must come from
    this stage after impact_trace.matter. No state or predictor is modified.
    """
    velocity = np.broadcast_to(m.v0[..., 0, :], face.shape).copy()
    shape = face.shape[:-1]
    power = np.zeros(shape)
    stats = dict(normal_rate=0., row_power=0., net_power=[0., 0.],
                 absolute_power=[0., 0.], face_speed=float(m.pair.v))
    if (not any(d['active'] for d in checks) and not dV.any() and not f.any()
            and not ds.any() and not dpi.any() and not gdot.any()):
        return power, velocity, stats
    tilted = impact_oblique._tilted(m)
    R = impact_oblique.rotation(m)
    if tilted:
        velocity = velocity @ R.T
    local_dv = dV[..., 0, :] @ R.T if tilted else dV[..., 0, :]
    partial = np.zeros_like(velocity)
    partial[..., :2] = local_dv[..., :2] + ds
    velocity += partial
    qdot = m.gradient(dV, partial @ R if tilted else partial)[..., 0, :, :]
    G = g[..., 0, :, :]
    dG = gdot[..., 0, :, :] if gdot.ndim == g.ndim else gdot
    q = Q[..., 0, :, :]
    v = m.v0[..., 0, :] + dV[..., 0, :] + m.vround[..., 0, :]
    force = f[..., 0, :]
    x = m.xface + t*m.v0[..., 0, :] + face
    if tilted:
        # Only the first index of Q is spatial. Contact rows and both
        # spatial indices of g must be expressed in the same local frame.
        L = np.eye(4)
        L[1:, 1:] = R
        G, dG = L @ G @ L.T, L @ dG @ L.T
        q, qdot = R @ q, R @ qdot
        v, force, x = v @ R.T, force @ R.T, x @ R.T
    args = m.w[..., 0], m.c[..., 0, :], m.sgn[..., 0], m.face_r
    if not pi.any():
        rhs = _traction_rate(G, dG, q, qdot, v, force, *args)
    else:
        jump = np.stack([d['jump'] for d in checks])
        if tilted:
            jump = jump @ R.T
        fa, fb = tr._split(force, dpi, tr.jump_scale(m))
        a = _traction_rate(G, dG, q, qdot, v+(1.-tr._B)*jump, fa, *args)
        b = _traction_rate(G, dG, q, qdot, v-tr._B*jump, fb, *args)
        rhs = tr._mean(a, b)
    vol = m.vol[..., 0]
    for j, d in enumerate(checks):
        reaction = d['reaction']
        if tilted:
            ids, weights, normals, lam = reaction
            reaction = ids, weights, normals @ R.T, lam
        vf, p, residual, row = _linearize(
            x[j].reshape(-1, 3), velocity[j].reshape(-1, 3), rhs[j].ravel(),
            d['stiffness'], vol.ravel(), reaction, 1.-2.*j)
        velocity[j] = vf.reshape(velocity[j].shape)
        power[j] = p.reshape(vol.shape)
        stats['normal_rate'] = max(stats['normal_rate'], residual)
        stats['row_power'] += row
        stats['net_power'][j] = float(np.sum(power[j]*vol))
        stats['absolute_power'][j] = float(np.sum(abs(power[j])*vol))
    if tilted:
        velocity = velocity @ R
    stats['face_speed'] = float(np.linalg.norm(velocity, axis=-1).max())
    return power, velocity, stats
