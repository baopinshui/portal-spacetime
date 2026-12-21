"""Signed finite-strain matter in a common (-+++) coordinate chart, c=1.

All results are per positive reference volume dX, in the proper orthonormal
reference frame of the labels. Q[i,A] = dx^i/dX^A. Either label orientation
is allowed. The mesh must check det Q against its original sign to detect
an inverted element. coeff = REF(2:5) = diag(W)/2, w = REF(5).

Inputs broadcast over leading axes. The phase sign multiplies L, canonical
momentum, both derivatives and all mass terms. Never combine unlike phases
before inverting momenta. No differentiations of reference data are needed.
"""
from typing import NamedTuple
import numpy as np
if __package__:
    from . import impact_material_jit as _kernels
else:
    import impact_material_jit as _kernels


class State(NamedTuple):
    L: np.ndarray
    p: np.ndarray
    dQ: np.ndarray
    dg: np.ndarray


class Mass(NamedTuple):
    D: np.ndarray
    b: np.ndarray
    r: np.ndarray


mesh_rates=_kernels.mesh_rates


def _dot(u, v):
    return np.einsum("...i,...i->...", u, v)


def _mv(A, v):
    return np.einsum("...ij,...j->...i", A, v)


def _outer(u, v):
    return u[..., :, None] * v[..., None, :]


def _inverse(A, spatial=False):
    # Inverse and determinant of each 3x3 matrix in a single pass.
    a, b, c = A[..., 0, 0], A[..., 0, 1], A[..., 0, 2]
    d, e, f = A[..., 1, 0], A[..., 1, 1], A[..., 1, 2]
    h, i, j = A[..., 2, 0], A[..., 2, 1], A[..., 2, 2]
    x, y, z = e*j-f*i, f*h-d*j, d*i-e*h
    det = a*x + b*y + c*z
    if spatial:
        if not np.all((a > 0.) & (a*e-b*d > 0.) & (det > 0.)):
            raise ValueError("spatial metric is not positive definite")
    elif not np.all(np.isfinite(det) & (det != 0.)):
        raise ValueError("singular material gradient")
    inv = np.empty(A.shape, dtype=float)
    inv[..., 0, 0], inv[..., 0, 1], inv[..., 0, 2] = x, c*i-b*j, b*f-c*e
    inv[..., 1, 0], inv[..., 1, 1], inv[..., 1, 2] = y, a*j-c*h, c*d-a*f
    inv[..., 2, 0], inv[..., 2, 1], inv[..., 2, 2] = z, b*h-a*i, a*e-b*d
    inv /= det[..., None, None]
    return inv, det


def _metric(g):
    gamma, shift = g[..., 1:, 1:], g[..., 1:, 0]
    gi, det = _inverse(gamma, spatial=True)
    beta = _mv(gi, shift)
    a2 = _dot(shift, beta) - g[..., 0, 0]
    if not np.all(a2 > 0.):
        raise ValueError("non-Lorentzian metric")
    return gamma, gi, beta, a2, det


def _material(g, Q, w, coeff, sign):
    gamma, gi, beta, a2, det = _metric(g)
    F, jac = _inverse(Q)
    d = np.abs(jac) * np.sqrt(det*a2)
    rho = 3.*w[..., None] + sign[..., None]*coeff
    if not (np.all(np.abs(sign) == 1.) and np.all(w >= 0.) and
            np.all(np.where(w[..., None] > 0., rho > 0., rho == 0.))):
        raise ValueError("invalid sign, weight or elastic stiffness")
    K = F.swapaxes(-1, -2) @ (rho[..., :, None] * F)
    return gamma, gi, beta, a2, F, d, K


def _timelike(s):
    if not np.all(s > 0.):
        raise ValueError("material velocity is not timelike")
    return np.sqrt(s)


def evaluate(g, Q, v, w, coeff, sign, *, heat=None):
    """Return State(L, p=dL/dv, dQ=dL/dQ, dg=dL/dg_cov).

    The symmetric full-matrix dg uses the sum over both off-diagonals.
    Contravariant stress T^ab = 2 dg^ab / (abs(det Q)*sqrt(-det g)).
    A nodal force gets dQ @ grad_X N + N * dg : grad_x g for its shape N.
    """
    return State(*_kernels.evaluate(g, Q, v, w, coeff, sign, heat=heat))


def mass_terms(g, Q, w, coeff, sign, *, heat=None):
    """Return Mass(D,b,r) with p = D v + b + r (g_i0 + gamma v)/sqrt(s).

    D, b, r may all be integrated with the same positive nodal quadrature
    weights if g and v are common to that node. s=-g((1,v),(1,v)).
    """
    D,b,r=_kernels.mass_terms(g, Q, w, coeff, sign)
    if heat is not None:
        # Pressureless internal energy per reference volume, comoving
        # with the labels. The action gains -sign*heat*d(tau)/dt.
        e=np.broadcast_to(np.asarray(heat,dtype=float),np.shape(r))
        if not np.all(np.isfinite(e)&(e>=0.)):raise ValueError('invalid internal energy')
        r=r+sign*e
    return Mass(D,b,r)


def _motion(g, v):
    gamma = g[..., 1:, 1:]
    b = g[..., 1:, 0]
    u = b + _mv(gamma, v)
    s = -g[..., 0, 0] - _dot(v, u+b)
    return gamma, u, s, _timelike(s)


def momentum(g, v, D, b, r):
    """Momentum from fixed (possibly nodally integrated) mass terms."""
    g, v, D, b, r = (np.asarray(x, dtype=float) for x in (g, v, D, b, r))
    _, u, _, root = _motion(g, v)
    return _mv(D, v) + b + (r/root)[..., None]*u


def jacobian(g, v, D, b, r):
    """Exact signed momentum Jacobian dp_i/dv^j at fixed g,Q."""
    g, v, D, r = (np.asarray(x, dtype=float) for x in (g, v, D, r))
    gamma, u, s, root = _motion(g, v)
    return D + (r/root)[..., None, None]*(gamma + _outer(u, u/s[..., None]))


def invert(g, p, D, b, r):
    """Recover coordinate velocity from signed (possibly lumped) momentum.

    In Eulerian velocity x=(v+beta)/alpha solve
      (alpha D/r + G gamma) x = (p-b+D beta)/r
    for the single Lorentz factor G. The same concave Newton equation as
    elastic.cu:transport_p starts at G=1. No time stepping or clipping.
    """
    return _kernels.invert(g, p, D, b, r)


def velocity(g, Q, p, w, coeff, sign, *, heat=None):
    """Pointwise Legendre inverse. See invert() for nodal momenta."""
    if heat is not None:return invert(g,p,*mass_terms(g,Q,w,coeff,sign,heat=heat))
    return _kernels.velocity(g, Q, p, w, coeff, sign)


def canonical(g,Q,p,w,coeff,sign,vround=0.,*,heat=None):
    """Legendre inverse and action evaluated with the same proper clock.

    The second output is identical to evaluate at ordinary boosts. Close
    to the light cone use the proper-velocity normalization from inversion,
    retaining the input chart velocity as an independent timelike check.
    """
    v,h=_kernels.kinematics(g,p,*mass_terms(g,Q,w,coeff,sign,heat=heat))
    v=v-vround
    return v,State(*_kernels.evaluate(g,Q,v,w,coeff,sign,h,heat))
