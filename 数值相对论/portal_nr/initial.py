"""Continuum constraint data for two independent signed relativistic solids.

The reference chart uses (x,y,z)=(s/h,theta,D*phi), proper time tau=ct/h,
lapse one, initial shift zero, and K=-Lie_n(gamma)/2. The only nonzero
extrinsic curvature component is K_xx=kappa. Metric and material maps
initially have their exact static values.
"""
import operator

import numpy as np


L = np.pi/2


def _split(momentum, W, w, *, causal=False):
    """Return *flow* velocities in the orthonormal frame, [sign, axis, point].

    Write u_sigma=-v_sigma=sigma H_sigma^{-1/2} a. Then the two energy
    increments cancel componentwise. For prescribed |u_sigma|^2 the
    momentum determines a by a diagonal solve. Only two squared norms per
    point remain implicit. Iterate on the branch continuous at zero.
    """
    V = 12*w
    sigma = np.array([1., -1.])[:, None, None]
    half_W = sigma * (0.5*W)
    s = np.zeros((2, 1, w.size))
    for _ in range(36):
        r = np.sqrt(1-s)
        if causal:
            # B = I - uu^T, J = sqrt(det B) = r. The new signed bulk
            # energy / w is 1.5 tr(B) + 6 J + 1.5 J^2. Its normal
            # energy increment is 3s + 6(1/r - 1). Factor out s
            # analytically so the static limit involves no subtraction.
            sqrt_H = np.sqrt(w*(3 + 6/(r*(1+r))) + 0.5*half_W)
            P = 6*w*(1 + 1/r) + half_W
        else:
            sqrt_H = np.sqrt(V*(1/(r*(1+r)) - 3*s/16) + 0.5*half_W)
            P = V*(1/r - s/4) + half_W
        a = momentum / (P/sqrt_H).sum(axis=0)
        u = sigma*a/sqrt_H
        updated = np.einsum('sik,sik->sk', u, u)[:, None, :]
        if not np.all(updated < 1):
            raise ValueError("Initial momentum outside small timelike branch")
        if np.max(abs(updated-s)) <= 8*np.finfo(float).eps:
            return u
        s = updated
    raise ValueError("The two elastic energy and momentum equations did not converge")


def data(x, y, z, D, amp, mode, cx=0., cy=0., radius=1., *, causal=False):
    """Return kappa, velocity_plus, velocity_minus on broadcastable coordinates.

    Each velocity is the initial material position derivative dy^i/dtau,
    with component axis first. All fields have dtype float64 and are zero
    outside the compact disturbance. Exterior points are allowed. Mode 0
    suppresses azimuthal modulation. With causal=False, mode 3 reproduces
    the section 4 data in 双外部传送门_非线性双弹性支撑.md for amp=0.05 and
    default geometry. Set causal=True for the trace/determinant material.
    The metric and K are unchanged, but velocities depend on the material.
    """
    D, amp, cx, cy, radius = map(float, (D, amp, cx, cy, radius))
    mode = operator.index(mode)
    if not np.isfinite([D, amp, cx, cy, radius]).all() or D <= 0 or radius <= 0 or mode < 0:
        raise ValueError("Need finite data, positive D and radius, and nonnegative integer mode")
    if amp and max(abs(cx), abs(cy)) + radius >= L:
        raise ValueError("Initial perturbation must have compact support inside the material")
    xyz = [np.asarray(q, dtype=np.float64) for q in (x, y, z)]
    if not all(np.isfinite(q).all() for q in xyz):
        raise ValueError("Nonfinite grid coordinate in initial data")
    shape = np.broadcast_shapes(*(q.shape for q in xyz))
    kappa = np.zeros(shape)
    plus = np.zeros((3, *shape))
    minus = np.zeros_like(plus)
    if not amp or not kappa.size:
        return kappa, plus, minus

    # Keep scratch space bounded on the full 3D problem, including dense
    # arrays from a non-Cartesian chart. No constitutive evaluation at corners.
    k = kappa.ravel()
    vp, vm = plus.reshape(3, -1), minus.reshape(3, -1)
    offset = 0
    for X, Y, Z in np.nditer(xyz, flags=['external_loop', 'buffered'],
                             order='C', buffersize=65536):
        f = 1 - ((X-cx)/radius)**2 - ((Y-cy)/radius)**2
        i = np.flatnonzero(f > 0)
        out = offset + i
        offset += f.size
        if not i.size:
            continue
        x0, y0, f = X[i], Y[i], f[i]
        if mode:
            phi = Z[i]/D
            envelope = amp*(1 + .3*np.cos(mode*phi) + .2*np.sin((mode+2)*phi))
            dphi = amp*(-.3*mode*np.sin(mode*phi) + .2*(mode+2)*np.cos((mode+2)*phi))
        else:
            envelope, dphi = amp, 0.
        k[out] = envelope*f**8

        c, a = np.cos(x0), np.cos(y0)
        b = L-c
        r = D+b*a
        J, T = c/b, c*a/r
        W = np.stack((-J-T, -J+J*T, -T+J*T))
        R = np.hypot(c, L*a)
        H = R + 8*c*(L*a)/R
        w = H/(1+H-c)
        # j_hat=(D_j K^j_i - D_i tr K)/sqrt(gamma_ii).
        momentum = np.stack((
            k[out]*np.sin(x0)*(1/b + a/r),
            16*(y0-cy)*envelope*f**7/(radius**2*b),
            -dphi*f**8/r,
        ))
        vel = _split(momentum, W, w, causal=causal)
        vel[:, 1] /= b
        vel[:, 2] *= D/r
        vp[:, out] = vel[0]
        vm[:, out] = vel[1]
    return kappa, plus, minus
