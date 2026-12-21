"""Frozen, traction-free surface and edge tests for the causal two-solid law.

See 双弹性门框_全形变体波因果与自由面.md, sections 5–7. The tests act on
orthonormal material coordinates. No state is modified or projected in place.
"""
import numpy as np


ETA_LIMIT = np.sqrt(2.) - 1.
GAMMA_LIMIT = (3. - 1./np.pi)/(3.*ETA_LIMIT)


def _spd(a, name):
    a = np.asarray(a, dtype=np.float64)
    if a.ndim != 3 or a.shape[1:] != (3, 3) or not np.isfinite(a).all():
        raise ValueError(f'{name} must contain finite (N,3,3) matrices')
    at = a.swapaxes(1, 2)
    if np.any(abs(a-at).max(axis=(1, 2)) > 1.e-12 * abs(a).max(axis=(1, 2))):
        raise ValueError(f'non-symmetric {name}')
    return .5*(a+at)


def _chol(a, name):
    try:
        return np.linalg.cholesky(a)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f'non-positive-definite {name}') from exc


def _minimum(s, t, p, m):
    """Minimum impedance and squared projection on the small-eigenvalue axis.

    With d=m alpha, x=sqrt(1+d), u=sqrt(1+m/p), q=st/m²,
    Z/m=q d-1+4/[x(x+u)]. Its d derivative is strictly increasing.
    A critical point satisfies q=2(2+r)/[x^4(1+r)^2], r=u/x.
    The stationary point of the sign-test quartic need not minimize Z.
    """
    q = (s/m)*(t/m)
    u = np.sqrt(1. + m/p)
    lo, hi = m/t, m/s

    def slope(d):
        x2 = 1. + d
        r = u/np.sqrt(x2)
        return q - (2./x2**2)*((2.+r)/(1.+r)**2)

    right = (s < t) & (slope(hi) <= 0.)
    inside = (s < t) & ~right & (slope(lo) < 0.)
    d = np.where(right, hi, lo)
    weight = right.astype(np.float64)
    if inside.any():
        # Both bounds are upper bounds on x*. Their minimum is within
        # (8/3)^(1/4) of x* by splitting at r=1. In log x the equation's
        # slope lies in [3,4] and curvature in [0,1]. Four Newton updates
        # from this analytic bound suffice for binary64 precision.
        lq, lu = np.log(q[inside]), np.log(u[inside])
        v = np.minimum((np.log(4.)-lq)/4., (np.log(2.)-lq-lu)/3.)
        for _ in range(4):
            r = np.exp(lu-v)
            f = lq + 4.*v - np.log(2.) - np.log(2.+r) + 2.*np.log1p(r)
            v -= f/(3. + 2./((1.+r)*(2.+r)))
        # Minimize over the physical interval, including a stationary
        # point coinciding with an endpoint to within roundoff.
        a, b = lo[inside], hi[inside]
        d[inside] = np.minimum(b, np.maximum(a, np.expm1(2.*v)))
        weight[inside] = (d[inside]-a)/(b-a)
    z = m*(q*d - 1. + 4./(1. + d + np.sqrt(1.+d)*u))
    return z, weight


def evaluate(B, C, axis):
    """Evaluate N open-face states, with reference normal 0 or 1.

    B and C have shape (N,3,3). C=3I+sigma W/(2w), w>0. The returned
    traction is the input state's unsigned traction magnitude divided by w.
    All other values use the zero-traction completion preserving (B^-1)_tt.
    eta>ETA_LIMIT suffices. impedance is the exact directional minimum of
    the frozen normal stiffness, negative for a short-wave surface mode.
    small_axis_weight is the squared direction cosine along the s axis
    (arbitrarily zero for s=t). All returned fields have shape (N,).
    """
    if axis not in (0, 1):
        raise ValueError('reference normal must be axis 0 or 1')
    B, C = _spd(B, 'B'), _spd(C, 'C')
    if B.shape != C.shape:
        raise ValueError('inconsistent B and C batches')
    # Factor with the normal first on B. The trailing Cholesky block L
    # satisfies LL^T=((B^-1)_tt)^-1 without explicitly inverting B.
    ntt = [axis, 1-axis, 2]
    ttn = ntt[1:] + ntt[:1]
    root = _chol(B[:, ntt][:, :, ntt], 'B')
    croot = _chol(C[:, ttn][:, :, ttn], 'C')
    with np.errstate(invalid='raise', divide='raise', over='raise'):
        # Normal nu=F^T e_n/sqrt(B_nn), B=FF^T. The vector below is
        # (CB-pI)e_n. Its B norm gives the spatial traction numerator.
        det_b = root.diagonal(axis1=1, axis2=2).prod(axis=1)**2
        pressure = .5*(np.einsum('nij,nji->n', C, B) - 3.*det_b)
        v = np.einsum('nij,nj->ni', C, B[:, :, axis])
        v[:, axis] -= pressure
        traction = np.linalg.norm(np.einsum('nji,nj->ni', root, v[:, ntt]),
                                  axis=1)/root[:, 0, 0]

        L = root[:, 1:, 1:]
        T = L.swapaxes(1, 2) @ C[:, ttn[:2]][:, :, ttn[:2]] @ L
        trace = T[:, 0, 0] + T[:, 1, 1]
        t = .5*(trace + np.hypot(T[:, 0, 0]-T[:, 1, 1], 2.*T[:, 0, 1]))
        det_l = L[:, 0, 0]*L[:, 1, 1]
        s = (det_l*croot[:, 0, 0]*croot[:, 1, 1])**2/t
        # For nearly equal eigenvalues the determinant quotient can round
        # up past t. Keep the labels ordered even in this limiting case.
        s, t = np.minimum(s, t), np.maximum(s, t)
        # m/p = 3st/det C. Use the same factors as in the spectrum.
        ratio = 3.*(det_l/croot[:, 2, 2])**2
        p = trace/(1.+ratio)
        m = ratio*p
        eta = np.minimum(s, p)/m
        impedance, weight = _minimum(s, t, p, m)
    return dict(eta=eta, impedance=impedance, traction=traction,
                small_axis_weight=weight, s=s, t=t, p=p, m=m)


def edge(B):
    """Conditional, two-phase sufficient bound at a vanishing-weight edge.

    Preserve the physical ring tangent Gram (B^-1)_zz and report the
    Frobenius deviation from the compatible common limit diag(1,1,gamma).
    Positive margin only certifies that limiting frozen wedge under the
    regularity hypotheses, never that the assumed common limit exists.
    """
    B = _spd(B, 'B')
    gamma = _chol(B, 'B')[:, 2, 2]**2
    delta = B.copy()
    delta[:, 0, 0] -= 1.
    delta[:, 1, 1] -= 1.
    delta[:, 2, 2] -= gamma
    return dict(gamma=gamma, margin=GAMMA_LIMIT-gamma,
                deviation=np.linalg.norm(delta, axis=(1, 2)))
