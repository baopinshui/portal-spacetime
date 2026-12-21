"""Frozen 3-D frictionless interface in the common local rest tetrad, c=1.

Use the causal elastic.cu law, separately for each phase.  w is included
in the impedances and compressive tractions.  The common phase sign is
removed while solving and restored in physical signed fluxes.  n points
from the left to the right body on BOTH sides.

normal_contact is a small-signal, unilateral Riemann problem at zero gap.
scatter is the active-contact derivative, with tangential slowness held
fixed.  Its amplitudes may have either sign.  For a loaded interface the
perturbation must be small enough to maintain compression.  At zero load
the active derivative is one-sided.  No finite-impact or gravity update.
"""
from dataclasses import dataclass
import numpy as np


def _vector(x):
    a = np.asarray(x, dtype=float)
    if a.shape != (3,) or not np.isfinite(a).all():
        raise ValueError("expected a finite three-vector")
    return a


def _normal(n):
    n = _vector(n)
    if abs(n @ n - 1.) > 1.e-13:
        raise ValueError("expected unit normal")
    return n


def _modes(A, B):
    """Solve A x = lambda B x for symmetric A, positive definite B."""
    L = np.linalg.cholesky(B)
    X = np.linalg.solve(L, A)
    roots, U = np.linalg.eigh(np.linalg.solve(L, X.T))
    return roots, np.linalg.solve(L.T, U)


class Phase:
    """Frozen coefficients in material axes. coeff = W_diag/2 as in REF.

    F maps rest-frame spatial increments to orthonormal label increments.
    At zero-weight edges there is no invertible point impedance.
    """

    def __init__(self, sign, w, coeff=(0., 0., 0.), F=None):
        if sign not in (-1, 1) or not 0. < w < np.inf:
            raise ValueError("expected a signed phase with positive weight")
        F = np.eye(3) if F is None else np.asarray(F, dtype=float)
        if F.shape != (3, 3) or not np.isfinite(F).all():
            raise ValueError("expected a finite 3x3 gradient")
        J = np.linalg.det(F)
        C = 3. + sign * _vector(coeff) / w
        if not (J > 0. and np.all(C > 0.)):
            raise ValueError("nonpositive density or stiffness")
        self.sign, self.w = sign, w
        self.Y = F.T @ np.diag(C) @ F
        self.m = 3. * J**2
        self.p = .5 * (np.trace(self.Y) - self.m)
        self.M = self.Y + (6. * J + self.m) * np.eye(3)

    def symbol(self, k):
        return (k @ k) * self.Y + self.m * np.outer(k, k)

    def impedance(self, n):
        """Rightgoing velocity to traction map. Z M^-1 Z = w^2 A(n)."""
        speeds2, U = _modes(self.symbol(_normal(n)), self.M)
        MU = self.M @ U
        return self.w * (MU * np.sqrt(speeds2)) @ MU.T

    def pressure(self, n):
        """Base traction must have no shear before active linearization."""
        yn = self.Y @ n
        if np.linalg.norm(yn - n * (n @ yn)) > 1.e-12 * np.linalg.norm(yn):
            raise ValueError("background traction has shear")
        return self.w * (n @ yn - self.p)

    def wave_traction(self, n, k, v):
        """Compression relative to the moving interface, Y n parallel to n.

        Displacement gradient is -v outer k. Linearize T n' - p_base n'
        including the change of unit normal. Dropping the divergence terms
        of the static Hessian here would give the wrong shear reflection.
        """
        yv, yk = self.Y @ v, self.Y @ k
        return self.w * ((n @ k) * yv + (n @ v) * yk
                         + (self.m * (k @ v) - k @ yv) * n)

    def branches(self, n, tangent):
        """Negative then positive normal group velocity, three modes each.

        Plane waves exp(i omega (k.x - t)), k=tangent+alpha*n. Solve the
        symmetric quadratic pencil alpha^2 A + alpha D - H on (v,alpha v).
        H>0 ensures three propagating roots of either sign and the group
        velocity sign follows from v^T(2 alpha A+D)v. No evanescent modes.
        """
        n, t = _normal(n), _vector(tangent)
        if abs(n @ t) > 1.e-13:
            raise ValueError("expected tangential slowness")
        self.pressure(n)
        A = self.symbol(n)
        D = self.m * (np.outer(n, t) + np.outer(t, n))
        H = self.M - self.symbol(t)
        O = np.zeros_like(A)
        if np.linalg.eigvalsh(H)[0] <= 1.e-13 * np.linalg.norm(self.M):
            raise ValueError("outside the strictly propagating regime")
        roots, X = _modes(np.block([[O, H], [H, -D]]),
                          np.block([[H, O], [O, A]]))
        V = X[:3] / np.linalg.norm(X[:3], axis=0)
        Q = np.column_stack([self.wave_traction(n, t + r*n, v)
                             for r, v in zip(roots, V.T)])
        return tuple(Branch(roots[s], V[:, s], Q[:, s])
                     for s in (slice(3), slice(3, 6)))


@dataclass
class Branch:
    alpha: np.ndarray
    velocity: np.ndarray
    traction: np.ndarray

    @property
    def Z(self):
        return np.linalg.solve(self.velocity.T, self.traction.T).T


@dataclass
class Interface:
    left: np.ndarray
    right: np.ndarray
    pressure: float
    signed_traction: np.ndarray


def _match(sign, n, left_free, right_free, left_response, right_response, unilateral):
    # Responses are the velocity changes per unit compressive pressure
    # with opposite signs absorbed. No equation couples the slip velocities.
    rate = n @ (left_free - right_free)
    compliance = n @ (left_response + right_response)
    if compliance <= 0.:
        raise ArithmeticError("nonpositive normal compliance")
    pressure = 0. if unilateral and rate <= 0. else rate / compliance
    return Interface(left_free - pressure * left_response,
                     right_free + pressure * right_response,
                     pressure, sign * pressure * n)


def normal_contact(a, b, n, va, vb, ta=(0., 0., 0.), tb=(0., 0., 0.)):
    """Velocity and total compression data on a flat, touching interface.

    ta and tb refer to the same n and include w but exclude sign. Released
    faces retain the free-boundary response to their own incident traction.
    """
    if a.sign != b.sign:
        raise ValueError("cannot join unlike phases")
    n = _normal(n)
    za, zb = a.impedance(n), b.impedance(n)
    fa = _vector(va) + np.linalg.solve(za, _vector(ta))
    fb = _vector(vb) - np.linalg.solve(zb, _vector(tb))
    return _match(a.sign, n, fa, fb, np.linalg.solve(za, n),
                  np.linalg.solve(zb, n), unilateral=True)


def scatter(a, b, n, tangent, va, vb=(0., 0., 0.)):
    """Active perturbation traces for arbitrary incident velocity amplitudes.

    Outgoing velocities equal the respective trace minus incident velocity.
    In general neither the reflected nor the transmitted field is a single
    polarization. The three wave vectors on each branch share only tangent.
    """
    if a.sign != b.sign:
        raise ValueError("cannot join unlike phases")
    n, va, vb = _normal(n), _vector(va), _vector(vb)
    pa, pb = a.pressure(n), b.pressure(n)
    scale = max(a.w * np.linalg.norm(a.Y), b.w * np.linalg.norm(b.Y))
    if min(pa, pb) < -1.e-12 * scale or abs(pa - pb) > 1.e-12 * scale:
        raise ValueError("require equal non-tensile background pressure")
    ao, ai = a.branches(n, tangent)
    bi, bo = b.branches(n, tangent)
    za, zb = ao.Z, bo.Z
    fa = va - np.linalg.solve(za, ai.Z @ va)
    fb = vb - np.linalg.solve(zb, bi.Z @ vb)
    return _match(a.sign, n, fa, fb, -np.linalg.solve(za, n),
                  np.linalg.solve(zb, n), unilateral=False)
