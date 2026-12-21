"""FP64 Einstein and lower-index wave-gauge residuals on a synchronized slice.

Each thread holds the metric, connection and spatial or mixed derivatives
of one point. The reference jets are reused for a whole azimuthal line.
The Cartesian path uses filled ghost cells, including the cross-sheet cut.
"""
import operator

import numpy as np
from numba import njit, prange

if __package__:
    from . import slicing
    from .geometry import L, metric
else:
    import slicing
    from geometry import L, metric


_A, _B = np.triu_indices(4)
_S = np.empty((4, 4), np.int64)
_S[_A, _B] = _S[_B, _A] = np.arange(10)
_M, _N = np.triu_indices(4, 1)
# Numba records the import name inside its cache but omits the package
# prefix from the file key. Keep the cache for the production CLI only.
_CACHE = not __package__


@njit(cache=_CACHE)
def _inverse(g, inv):
    """Spatial cofactors and the time Schur complement, even at g_00 = 0."""
    a, b, c, d, e, f = g[4], g[5], g[6], g[7], g[8], g[9]
    A, B, C = d*f-e*e, c*e-b*f, b*e-c*d
    D, E, F = a*f-c*c, b*c-a*e, a*d-b*b
    det = a*A+b*B+c*C
    if not (a > 0. and F > 0. and det > 0. and np.isfinite(det)):
        return False
    w = 1./det
    u, v, r = g[1], g[2], g[3]
    x, y, z = w*(A*u+B*v+C*r), w*(B*u+D*v+E*r), w*(C*u+E*v+F*r)
    lapse2 = x*u+y*v+z*r-g[0]
    if not (lapse2 > 0. and np.isfinite(lapse2)):
        return False
    s = 1./lapse2
    inv[0, 0] = -s
    inv[0, 1] = inv[1, 0] = s*x
    inv[0, 2] = inv[2, 0] = s*y
    inv[0, 3] = inv[3, 0] = s*z
    inv[1, 1] = A*w-s*x*x
    inv[2, 2] = D*w-s*y*y
    inv[3, 3] = F*w-s*z*z
    inv[1, 2] = inv[2, 1] = B*w-s*x*y
    inv[1, 3] = inv[3, 1] = C*w-s*x*z
    inv[2, 3] = inv[3, 2] = E*w-s*y*z
    return True


@njit(cache=_CACHE)
def _einstein(p, q, inv, lower, upper, result, curvature):
    """Both metric slots and derivative pairs in q use packed symmetric order."""
    for k in range(10):
        a, b = _A[k], _B[k]
        for l in range(4):
            lower[k, l] = .5*(p[a, _S[l, b]]+p[b, _S[l, a]]-p[l, k])
        for m in range(4):
            upper[k, m] = (inv[m, 0]*lower[k, 0]+inv[m, 1]*lower[k, 1]
                           + inv[m, 2]*lower[k, 2]+inv[m, 3]*lower[k, 3])
    if not curvature:
        return
    # Only R_{mnij} with i,j spatial enters G^0_mu, eliminating all d_tt g.
    result[:] = 0.
    for a in range(3, 6):
        i, j = _M[a], _N[a]
        for b in range(6):
            m, n = _M[b], _N[b]
            mi, mj, ni, nj = _S[m, i], _S[m, j], _S[n, i], _S[n, j]
            r = .5*(q[ni, mj]+q[mj, ni]-q[nj, mi]-q[mi, nj])
            for l in range(4):
                r += lower[mj, l]*upper[ni, l] - lower[mi, l]*upper[nj, l]
            result[0] -= r*(inv[i, m]*inv[j, n]-inv[i, n]*inv[j, m])
            result[i] += r*(inv[0, m]*inv[j, n]-inv[0, n]*inv[j, m])
            result[j] -= r*(inv[0, m]*inv[i, n]-inv[0, n]*inv[i, m])


@njit(cache=_CACHE, inline='always')
def _slope(f, k, l, r, w):
    return w[0]*(f[k]-f[k+l])+w[1]*(f[k+r]-f[k])


@njit(cache=_CACHE, inline='always')
def _curvature(f, k, l, r, w):
    return w[3]*(f[k+r]-f[k])-w[2]*(f[k]-f[k+l])


@njit(cache=_CACHE, inline='always')
def _cross(f, k, l, r, w, d, u, v):
    left = _slope(f, k+d, l, r, w)
    center = _slope(f, k, l, r, w)
    right = _slope(f, k+u, l, r, w)
    return v[0]*(center-left)+v[1]*(right-center)


@njit(cache=_CACHE)
def _jets(frame, k, X, Y, m, n, wx, wy, wz, base, row, p0, q0, g, p, q, curvature):
    """Mixed d_i d_j = D_j D_i, with nonzero center weights on graded axes."""
    for s in range(10):
        f = frame[s]
        g[s] = base[s, row]+f[k]
        p[0, s] = frame[s+10, k]
        p[1, s] = p0[1, s]+_slope(f, k, -X, X, wx)
        p[2, s] = p0[2, s]+_slope(f, k, -Y, Y, wy)
        p[3, s] = _slope(f, k, m, n, wz)
        if curvature and s >= 4:
            v = frame[s+10]
            q[1, s] = _slope(v, k, -X, X, wx)
            q[2, s] = _slope(v, k, -Y, Y, wy)
            q[3, s] = _slope(v, k, m, n, wz)
        if curvature and s >= 1:
            q[4, s] = q0[4, s]+_curvature(f, k, -X, X, wx)
            q[5, s] = q0[5, s]+_cross(f, k, -X, X, wx, -Y, Y, wy)
            q[6, s] = _cross(f, k, -X, X, wx, m, n, wz)
            q[7, s] = q0[7, s]+_curvature(f, k, -Y, Y, wy)
            q[8, s] = _cross(f, k, -Y, Y, wy, m, n, wz)
            q[9, s] = _curvature(f, k, m, n, wz)


@njit(cache=_CACHE)
def _store(k, dst, tcov, g, inv, upper, upper0, e, e0, t0, R, C):
    valid = True
    for i in range(4):
        if R.shape[1]:
            t = 0.
            if tcov.shape[1]:
                for j in range(4):
                    t += inv[0, j]*tcov[_S[j, i], k]
                if i == 0:
                    t -= t0
            r = e[i]-e0[i]-t
            R[i, dst] = r
            valid = valid and np.isfinite(r)
        # Lower with the current full metric. Subtracting connections first
        # keeps the unperturbed gauge exactly zero across the chart seams.
        cu = 0.
        for s in range(10):
            a, b = _A[s], _B[s]
            cu += (1. if a == b else 2.)*inv[a, b]*(upper[s, i]-upper0[s, i])
        for j in range(4):
            C[j, dst] += g[_S[i, j]]*cu
        valid = valid and np.isfinite(cu)
    for i in range(4):
        valid = valid and np.isfinite(C[i, dst])
    return valid


@njit(parallel=True, nogil=True, cache=_CACHE)
def _evaluate(frame, tcov, sites, width, nx, ny, nz, xw, yw, wz, base, grad, t0, R, C, mu,
              probe=None):
    box = width > 0
    ax,ay,stride=(1,1,1) if probe is None else probe
    nxp,nyp,nzp=(nx-1-ax+stride-1)//stride,(ny-1-ay+stride-1)//stride,(nz+stride-1)//stride
    curvature = R.shape[1] != 0
    X, Y = (width*width, width) if box else (ny*nz, nz)
    groups = (sites.size+127)//128 if box else nxp*nyp
    failures = 0
    for batch in prange(groups):
        line = np.int64(batch)
        x, y, row = 0, 0, 0
        start, stop = line*128, min(line*128+128, sites.size)
        if not box:
            x, y = (line//nyp)*stride+ax, (line%nyp)*stride+ay
            row = x*ny+y
            start, stop = row*nz, (row+1)*nz
        wx, wy = xw[x], yw[y]
        p0 = np.zeros((4, 10))
        q0 = np.zeros((10, 10))
        upper0 = np.zeros((10, 4))
        e0 = np.zeros(4)
        g, p, q = np.empty(10), np.empty((4, 10)), np.empty((10, 10))
        inv = np.empty((4, 4))
        lower, upper = np.empty((10, 4)), np.empty((10, 4))
        e = np.empty(4)
        bad = 0
        if not box:
            for s in range(10):
                b = base[s]
                g[s] = b[row]
                p0[1, s], p0[2, s] = grad[0, s, row], grad[1, s, row]
                if curvature:
                    q0[4, s] = _curvature(b, row, -ny, ny, wx)
                    q0[5, s] = _cross(b, row, -ny, ny, wx, -1, 1, wy)
                    q0[7, s] = _curvature(b, row, -1, 1, wy)
            if not _inverse(g, inv):
                bad += 1
            else:
                _einstein(p0, q0, inv, lower, upper0, e0, curvature)
        for pos in range(start, stop, stride):
            k = sites[pos] if box else pos
            d = pos if probe is None else line*nzp+(pos-start)//stride
            m = nz-1 if not box and pos == start else -1
            n = 1-nz if not box and pos == stop-1 else 1
            _jets(frame, k, X, Y, m, n, wx, wy, wz, base, row, p0, q0, g, p, q, curvature)
            if not _inverse(g, inv):
                bad += 1
                continue
            _einstein(p, q, inv, lower, upper, e, curvature)
            if not _store(k, d, tcov, g, inv, upper, upper0, e, e0, t0[row], R, C):
                bad += 1
            if mu.size and mu[row]!=0.:
                alpha=1./np.sqrt(-inv[0,0])
                C[0,d]+=mu[row]*(.25*(alpha*alpha+inv[0,0])-.5*(g[0]+alpha*alpha)/alpha)
                for i in range(1,4):
                    C[i,d]-=.5*mu[row]*g[i]/alpha
                if not np.isfinite(C[0,d]+C[1,d]+C[2,d]+C[3,d]):bad+=1
            if probe is not None:
                # Independent CPU diagnostic uses contravariant gauge and
                # the full source, before subtraction of the static defect.
                for i in range(4):
                    h,s=0.,0.
                    for j in range(4):
                        h+=inv[i,j]*C[j,d]
                        s+=inv[0,j]*tcov[_S[i,j],k]
                    C[i+4,d]=h
                    R[i+4,d]=s
        failures += bad
    if failures:
        raise FloatingPointError('invalid slice metric or nonfinite projection residual')


def _weights(h):
    if not (np.isfinite(h) and h > 0):
        raise ValueError('positive spacing required')
    return np.array([.5/h, .5/h, 1./h**2, 1./h**2])


def _axis(a, n):
    if a.shape != (n,) or not np.isfinite(a).all() or not np.all(np.diff(a) > 0.):
        raise ValueError('collar axes must match the grid and increase strictly')
    l, r = np.diff(a)[:-1], np.diff(a)[1:]
    w = np.zeros((n, 4))
    w[1:-1] = np.column_stack((r/((l+r)*l), l/((l+r)*r), 2/((l+r)*l), 2/((l+r)*r)))
    return w


def collar_geometry(info):
    """Return gbar[4,4,nx,ny], x[nx], y[ny], dz on the adaptive collar."""
    x, y = (np.asarray(a, dtype=np.float64) for a in info['axes_xy'])
    return metric(x[:, None], y[None, :], float(info['D']))[0], x, y, float(info['spacing'][3])


def collar(frame, tcov, info, *, gauge_only=False,probe=None):
    """Return (R_mu, C_mu) of shape (4,nx,ny,nz). The x,y edge is zero.

    Inputs are the metric perturbation and its time derivative, and the
    complete covariant stress in upper-triangle order, as in constraints.check.
    With gauge_only=True, tcov may be None and the result is (None, C_mu).
    """
    if (frame.ndim != 4 or frame.shape[0] != 20 or min(frame.shape[1:]) < 3
            or (not gauge_only and (tcov is None or tcov.shape != (10, *frame.shape[1:])))):
        raise ValueError('invalid collar field or stress shape')
    if frame.dtype != np.float64 or (not gauge_only and tcov.dtype != np.float64):
        raise TypeError('projection requires FP64 arrays')
    nx, ny, nz = frame.shape[1:]
    _, dx, dy, dz = info['spacing']
    D = float(info['D'])
    if 'axes_xy' in info:
        x, y = (np.asarray(a, dtype=np.float64) for a in info['axes_xy'])
        xw, yw = _axis(x, nx), _axis(y, ny)
    else:
        _, x0, y0, _ = info['origin']
        x, y = x0+dx*np.arange(nx), y0+dy*np.arange(ny)
        xw, yw = np.tile(_weights(dx), (nx, 1)), np.tile(_weights(dy), (ny, 1))
    x, y = x[:, None], y[None, :]
    bg, grad = metric(x, y, D)
    base = bg[_A, _B].reshape(10, -1)
    grad = np.ascontiguousarray(grad[:, _A, _B]).reshape(2, 10, -1)
    b = L-np.cos(x)
    j, t = np.cos(x)/b, np.cos(x)*np.cos(y)/(D+b*np.cos(y))
    t0 = np.where((abs(x) <= L+1.e-12) & (abs(y) <= L+1.e-12), j+t-j*t, 0.)
    if probe is not None:
        ax,ay,stride=probe
        if gauge_only or min(probe)<1 or ax>=nx-1 or ay>=ny-1:
            raise ValueError('invalid collar probe')
        count=len(range(ax,nx-1,stride))*len(range(ay,ny-1,stride))*len(range(0,nz,stride))
        C=np.zeros((8,count))
    else:
        C = np.zeros((4, nx*ny*nz))
    R = np.empty((4, 0)) if gauge_only else np.zeros_like(C)
    source = np.empty((10, 0)) if gauge_only else tcov.reshape(10, -1)
    _evaluate(frame.reshape(20, -1), source, np.empty(0, np.int64), 0,
              nx, ny, nz, xw, yw, _weights(dz), base, grad, t0.ravel(), R, C,
              slicing.weights(info,x,y).ravel() if info.get('slicing') else np.empty(0),probe)
    if probe is not None:
        return np.vstack((C[4:],R[:4])),R[4:]
    return (None if gauge_only else R.reshape(4, nx, ny, nz)), C.reshape(4, nx, ny, nz)


def cartesian(frame, sites, width, h, *, gauge_only=False):
    """Vacuum (R_mu, C_mu) at the supplied centers in padded block order.

    frame has shape (20,N), width includes the halos. The two outputs
    have shape (4,len(sites)) in precisely the order of the input sites.
    With gauge_only=True, the result is (None, C_mu).
    """
    w = operator.index(width)
    sites = np.asarray(sites)
    if (frame.ndim != 2 or frame.shape[0] != 20 or w < 3 or frame.shape[1] % w**3
            or sites.ndim != 1 or sites.dtype.kind not in 'iu'):
        raise ValueError('invalid Cartesian block layout')
    if frame.dtype != np.float64:
        raise TypeError('projection requires FP64 arrays')
    sites = np.ascontiguousarray(sites, dtype=np.int64)
    if sites.size and (sites.min() < 0 or sites.max() >= frame.shape[1]):
        raise ValueError('Cartesian center out of range')
    for step in (1, w, w*w):
        k = (sites//step) % w
        if (k == 0).any() or (k == w-1).any():
            raise ValueError('Cartesian stencil would leave its block')
    weight = _weights(h)
    axis = weight.reshape(1, 4)
    base = np.zeros((10, 1))
    base[[0, 4, 7, 9], 0] = -1., 1., 1., 1.
    R = np.empty((4, 0 if gauge_only else sites.size))
    C = np.zeros((4, sites.size))
    _evaluate(frame, np.empty((10, 0)), sites, w, 0, 0, 0, axis, axis, weight,
              base, np.empty((2, 10, 0)), np.zeros(1), R, C, np.empty(0))
    return (None if gauge_only else R), C
