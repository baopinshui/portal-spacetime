"""Linear response of the discrete momentum constraints at fixed metric.

With G = gamma^{-1}, w = delta(d_tau gamma), and first differences D,
    delta S_i = factor * (G^{jk}(D_j w_ki - D_i w_jk) + zero[i] @ w).
Arrays are in C site order on the selected rectangle including its boundary,
with the complete periodic z axis. Symmetric components use xx,xy,xz,yy,yz,zz.
The six columns of zero already account for symmetric multiplicities.
"""
import numpy as np
from numba import njit, prange

if __package__:
    from .geometry import metric
else:
    from geometry import metric


_I, _J = np.triu_indices(3)
_S = np.array([[4, 5, 6], [5, 7, 8], [6, 8, 9]])


def _axis(x, selection):
    lo, hi, step = selection.indices(len(x))
    if step != 1 or not 1 <= lo < hi < len(x):
        raise ValueError('momentum subdomain needs one exterior node on each side')
    hm = x[lo:hi]-x[lo-1:hi-1]
    hp = x[lo+1:hi+1]-x[lo:hi]
    if not (np.all(hm > 0.) and np.all(hp > 0.)):
        raise ValueError('momentum coordinates must increase strictly')
    return lo, x[lo:hi], np.column_stack((hp/(hm*(hm+hp)), hm/(hp*(hm+hp)),
                                           .5*(hm+hp), 1./(hm*hp)))


@njit(parallel=True, nogil=True, cache=not __package__)
def _build(u, base, grad, i0, j0, wx, wy, dz, G, factor, zero, vol, pre, beta):
    ny, nz = u.shape[2], u.shape[3]
    bad = 0
    for line in prange(len(wx)*len(wy)):
        row = np.int64(line)
        a, b = row//len(wy), row%len(wy)
        i, j = i0+a, j0+b
        x0, x1, dx, xx = wx[a]
        y0, y1, dy, yy = wy[b]
        p = np.empty((3, 10))
        inv = np.empty((3, 3))
        L = np.empty((3, 3, 3))
        acc, B, diag = np.empty(3), np.empty(3), np.empty(3)
        failures = 0
        for k in range(nz):
            n = row*nz+k
            x = base[0, row]+u[4, i, j, k]
            y = base[1, row]+u[5, i, j, k]
            z = base[2, row]+u[6, i, j, k]
            d = base[3, row]+u[7, i, j, k]
            e = base[4, row]+u[8, i, j, k]
            f = base[5, row]+u[9, i, j, k]
            c0, c1, c2 = d*f-e*e, z*e-y*f, y*e-z*d
            c3, c4, c5 = x*f-z*z, y*z-x*e, x*d-y*y
            det = x*c0+y*c1+z*c2
            if not (x > 0. and c5 > 0. and det > 0. and np.isfinite(det)):
                failures += 1
                continue
            q = 1./det
            inv[0, 0], inv[1, 1], inv[2, 2] = c0*q, c3*q, c5*q
            inv[0, 1] = inv[1, 0] = c1*q
            inv[0, 2] = inv[2, 0] = c2*q
            inv[1, 2] = inv[2, 1] = c4*q
            diag[0], diag[1], diag[2] = x, d, f
            t, v, w = u[1, i, j, k], u[2, i, j, k], u[3, i, j, k]
            X = inv[0, 0]*t+inv[0, 1]*v+inv[0, 2]*w
            Y = inv[1, 0]*t+inv[1, 1]*v+inv[1, 2]*w
            Z = inv[2, 0]*t+inv[2, 1]*v+inv[2, 2]*w
            alpha2 = 1.-u[0, i, j, k]+X*t+Y*v+Z*w
            if not (alpha2 > 0. and np.isfinite(alpha2)):
                failures += 1
                continue
            beta[n, 0], beta[n, 1], beta[n, 2] = X, Y, Z
            factor[n] = -.5/np.sqrt(alpha2)
            vol[n] = dx*dy*dz*np.sqrt(det)
            scale = 4.*alpha2/(vol[n]*(inv[0, 0]*xx+inv[1, 1]*yy+inv[2, 2]/(dz*dz)))
            for s in range(6):
                l, m = _I[s], _J[s]
                G[n, s] = inv[l, m]
                pre[n, s] = scale*diag[l]*diag[m]*(1. if l == m else .5)

            # Match projection_residual._jets, including the reference gradient.
            km, kp = (k-1 if k else nz-1), (k+1 if k+1 < nz else 0)
            for s in range(10):
                center = u[s, i, j, k]
                p[0, s] = x0*(center-u[s, i-1, j, k])+x1*(u[s, i+1, j, k]-center)
                p[1, s] = y0*(center-u[s, i, j-1, k])+y1*(u[s, i, j+1, k]-center)
                p[2, s] = (u[s, i, j, kp]-u[s, i, j, km])*(.5/dz)
                if s >= 4:
                    p[0, s] += grad[0, s-4, row]
                    p[1, s] += grad[1, s-4, row]
            # acc_r = partial_r ln(alpha) from the same metric jet, not
            # a finite difference of the lapse. L_r = G partial_r gamma.
            for r in range(3):
                acc[r] = (-p[r, 0]+2.*(X*p[r, 1]+Y*p[r, 2]+Z*p[r, 3])
                          -X*X*p[r, 4]-Y*Y*p[r, 7]-Z*Z*p[r, 9]
                          -2.*(X*Y*p[r, 5]+X*Z*p[r, 6]+Y*Z*p[r, 8]))/(2.*alpha2)
                for l in range(3):
                    for m in range(3):
                        L[r, l, m] = (inv[l, 0]*p[r, m+4]+inv[l, 1]*p[r, _S[1, m]]
                                      +inv[l, 2]*p[r, _S[2, m]])
            # B^l = G^{jk} Gamma^l_jk + G^{lj} acc_j
            for l in range(3):
                h = 0.
                for r in range(3):
                    h += inv[l, r]*(acc[r]-.5*(L[r, 0, 0]+L[r, 1, 1]+L[r, 2, 2]))
                    for m in range(3):
                        h += inv[r, m]*L[r, l, m]
                B[l] = h
            # Contract (.5 L_r G + acc_r G) : w - B^l w_lr.
            for r in range(3):
                for s in range(6):
                    l, m = _I[s], _J[s]
                    h = (acc[r]*inv[l, m]+.5*(L[r, l, 0]*inv[0, m]+L[r, l, 1]*inv[1, m]
                                                 +L[r, l, 2]*inv[2, m]))
                    if l != m:
                        h *= 2.
                        if l == r:h -= B[m]
                    if m == r:h -= B[l]
                    zero[n, r, s] = h
                    if not np.isfinite(h):failures += 1
        bad += failures
    if bad:
        raise FloatingPointError('invalid slice or nonfinite momentum coefficients')


class Symbol:
    """Build fixed-metric velocity-to-momentum coefficients on a collar patch."""
    def __init__(self, q, u, xslice, yslice):
        if u.shape != (20, *q.shape) or u.dtype != np.float64:
            raise ValueError('expected full FP64 collar frame')
        i, x, wx = _axis(q.x, xslice)
        j, y, wy = _axis(q.y, yslice)
        g, p = metric(x[:, None], y[None, :], q.D)
        base = np.ascontiguousarray(g[_I+1, _J+1]).reshape(6, -1)
        grad = np.ascontiguousarray(p[:, _I+1, _J+1]).reshape(2, 6, -1)
        self.shape = (len(x), len(y), q.shape[2])
        n = int(np.prod(self.shape))
        self.G = np.empty((n, 6))
        self.factor = np.empty(n)
        self.zero = np.empty((n, 3, 6))
        self.vol = np.empty(n)
        self.pre = np.empty((n, 6))
        self.beta = np.empty((n, 3))
        _build(u, base, grad, i, j, wx, wy, q.dz, self.G, self.factor,
               self.zero, self.vol, self.pre, self.beta)
