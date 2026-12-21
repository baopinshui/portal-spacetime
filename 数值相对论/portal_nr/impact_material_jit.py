"""Point-local CPU kernels for the signed causal material.

All loops use strict float64 operations. Scratch matrices live across the
batch and every element has its own Newton termination, independent of
strides, phase grouping, and the other elements' iteration counts.
"""
import math
import numpy as np
from numba import njit

# Numba's disk cache serializes the import name. Only the standalone script
# mode writes it so package imports never depend on a top-level sys.path.
_CACHE = not __package__


def _flat(a, batch, tail):
    shape = batch + tail
    if a.shape != shape:
        a = np.broadcast_to(a, shape)
    # Normalize strides and read-only broadcast views once at the boundary.
    if not (a.flags.c_contiguous and a.flags.writeable and a.flags.aligned):
        a = a.copy(order="C")
    return a.reshape((-1,) + tail)


def _batch(data, tails):
    arrays = [np.asarray(a, dtype=np.float64) for a in data]
    shape = np.broadcast_shapes(*(a.shape[:a.ndim-len(tail)]
                                  for a, tail in zip(arrays, tails)))
    return shape, tuple(_flat(a, shape, tail) for a, tail in zip(arrays, tails))


@njit(inline="always")
def _inv(A, out, spatial):
    a, b, c = A[0, 0], A[0, 1], A[0, 2]
    d, e, f = A[1, 0], A[1, 1], A[1, 2]
    h, i, j = A[2, 0], A[2, 1], A[2, 2]
    x, y, z = e*j-f*i, f*h-d*j, d*i-e*h
    det = a*x + b*y + c*z
    if spatial:
        if not (a > 0. and a*e-b*d > 0. and det > 0.):
            raise ValueError("spatial metric is not positive definite")
    elif det == 0. or not math.isfinite(det):
        raise ValueError("singular material gradient")
    out[0, 0], out[0, 1], out[0, 2] = x/det, (c*i-b*j)/det, (b*f-c*e)/det
    out[1, 0], out[1, 1], out[1, 2] = y/det, (a*j-c*h)/det, (c*d-a*f)/det
    out[2, 0], out[2, 1], out[2, 2] = z/det, (b*h-a*i)/det, (a*e-b*d)/det
    return det


@njit(inline="always")
def _dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


@njit(inline="always")
def _adm(g, gi, beta):
    det = _inv(g[1:, 1:], gi, True)
    for i in range(3):
        beta[i] = _dot(gi[i], g[1:, 0])
    a2 = _dot(g[1:, 0], beta) - g[0, 0]
    if not a2 > 0.:
        raise ValueError("non-Lorentzian metric")
    return a2, det


@njit(inline="always")
def _material(g, Q, w, coeff, sign, gi, beta, F, K):
    a2, det = _adm(g, gi, beta)
    jac = _inv(Q, F, False)
    a = 3.*w + sign*coeff[0]
    b = 3.*w + sign*coeff[1]
    c = 3.*w + sign*coeff[2]
    if not (abs(sign) == 1. and ((w > 0. and a > 0. and b > 0. and c > 0.)
                                or (w == 0. and a == b == c == 0.))):
        raise ValueError("invalid sign, weight or elastic stiffness")
    # K=F^T diag(3w+sign*coeff) F. Store one rounded value per symmetric pair.
    for i in range(3):
        for j in range(i+1):
            kij = F[0, i]*(a*F[0, j]) + F[1, i]*(b*F[1, j]) + F[2, i]*(c*F[2, j])
            K[i, j] = K[j, i] = kij
    return a2, abs(jac)*math.sqrt(det*a2)


@njit(cache=_CACHE, nogil=True)
def _mesh_rates(g,Q,v,hat,orientation,widths,pitch,tangent):
    """Reduce material CFL, proper clock and determinant in one pass."""
    J=np.empty((3,3))
    F=np.empty((3,3))
    gi=np.empty((3,3))
    beta=np.empty(3)
    z=np.empty(3)
    Jgi=np.empty((3,3))
    rate=speed2=0.
    clock=jac=math.inf
    for i in range(len(v)):
        j=i%len(hat)
        det=_inv(Q[i],F,False)*orientation[j]
        if det<=0.:raise ArithmeticError("folded material volume")
        jac=min(jac,det)
        a2,_=_adm(g[i],gi,beta)
        for a in range(3):
            z[a]=v[i,a]+beta[a]
            h=pitch if a==0 else (tangent if a==1 else widths[i%len(widths)])
            for b in range(3):
                J[a,b]=_dot(hat[j,a],F[:,b])/h
        adv=w=s=0.
        for a in range(3):
            adv+=abs(_dot(J[a],z))
            s+=z[a]*_dot(g[i,a+1,1:],z)
            for b in range(3):
                Jgi[a,b]=_dot(J[a],gi[:,b])
            for b in range(3):
                w+=abs(_dot(Jgi[a],J[b]))
        r=adv+math.sqrt(a2*w)
        if not (math.isfinite(r) and a2>s):raise ArithmeticError("noncausal material")
        rate=max(rate,r)
        clock=min(clock,a2-s)
        speed2=max(speed2,s/a2)
    return rate,clock,math.sqrt(speed2),jac


def mesh_rates(m,g,Q,v):
    """Hat, reference orientation and widths are shared by both signs."""
    return _mesh_rates(g.reshape(-1,4,4),Q.reshape(-1,3,3),v.reshape(-1,3),
                       m.hat.reshape(-1,3,3),m.orientation.ravel(),m.widths,
                       m.mesh.pitch,m.mesh.tangent or m.mesh.pitch)


@njit(cache=_CACHE, nogil=True)
def _evaluate(g, Q, v, w, coeff, sign, proper, heat):
    n = len(g)
    L, p = np.empty(n), np.empty((n, 3))
    dQ, dg = np.empty((n, 3, 3)), np.empty((n, 4, 4))
    gi, beta = np.empty((3, 3)), np.empty(3)
    F, K = np.empty((3, 3)), np.empty((3, 3))
    z, u, q, Kq = np.empty(3), np.empty(3), np.empty(3), np.empty(3)
    H, R = np.empty((3, 3)), np.empty((3, 3))
    flux, KR = np.empty((3, 3)), np.empty((3, 3))
    C=np.empty((3,3))
    A=np.empty((3,3))
    B=np.empty((3,3))
    W=np.empty((3,3))
    rho=np.empty(3)
    for k in range(n):
        sig = sign[k]
        a2, d = _material(g[k], Q[k], w[k], coeff[k], sig, gi, beta, F, K)
        for i in range(3):
            z[i] = v[k, i] + beta[i]
            q[i] = z[i]/a2
        trace = 0.
        for i in range(3):
            u[i] = _dot(g[k, i+1, 1:], z)
            Kq[i] = _dot(K[i], q)
            for j in range(3):
                H[i, j] = gi[i, j] - z[i]*q[j]
                R[i, j] = gi[i, j] - q[i]*beta[j]
                trace += K[i, j]*H[i, j]
        s = a2 - _dot(z, u)
        if not s > 0.:
            raise ValueError("material velocity is not timelike")
        root = math.sqrt(s)
        # Roundoff in alpha^2-z.gamma.z grows as the square of the
        # Lorentz factor. Once more than 12 bits would be cancelled,
        # evaluate the same action with the clock from the inverse map.
        # At lower boosts keep precisely the incoming reference arithmetic.
        boosted=len(proper) and proper[k]*proper[k]*4096.<a2
        if boosted:
            root=proper[k]
            s=root*root
            det=_inv(g[k,1:,1:],gi,True)
            C[0,0],C[0,1],C[0,2]=0.,-u[2],u[1]
            C[1,0],C[1,1],C[1,2]=u[2],0.,-u[0]
            C[2,0],C[2,1],C[2,2]=-u[1],u[0],0.
            # H = (s gamma^-1 + [u]x gamma [u]x^T / det(gamma))/alpha^2.
            # Contract F H F^T as a sum of two Gram matrices. Forming
            # K first and only then contracting K:H would still amplify
            # cancellation for an oblique boost.
            for i in range(3):
                rho[i]=3.*w[k]+sig*coeff[k,i]
                for j in range(3):
                    A[i,j]=_dot(F[i],C[:,j])
                    B[i,j]=_dot(F[i],gi[j])
                for j in range(3):
                    W[i,j]=_dot(A[i],g[k,j+1,1:])
            trace=0.
            for i in range(3):
                for j in range(3):
                    H[i,j]=(s*_dot(B[i],F[j])+_dot(W[i],A[j])/det)/a2
                trace+=rho[i]*H[i,i]
        bulk = 3.*w[k]/d
        pressure = .5*(d*trace - bulk*s)
        rest=6.*w[k]
        if len(heat):
            if not (heat[k]>=0. and math.isfinite(heat[k])):raise ValueError('invalid internal energy')
            rest+=heat[k]
        dust = rest/root + bulk
        L[k] = -sig*(rest*root + .5*(bulk*s + d*trace))
        for i in range(3):
            p[k, i] = sig*(dust*u[i] + d*Kq[i])
            for j in range(3):
                if boosted:
                    flux[i,j]=d*(rho[0]*F[0,i]*H[0,j]+rho[1]*F[1,i]*H[1,j]+
                                 rho[2]*F[2,i]*H[2,j])-pressure*F[j,i]
                else:
                    flux[i, j] = d*_dot(K[i], H[:, j])
                KR[i, j] = _dot(K[i], R[:, j])
            if not boosted:flux[i, i] -= pressure

        # P=(-v,I), G=g^{-1}. 2 dg/sign = dust V V^T + d G P^T K P G
        # - pressure G. R is the spatial block of P G.
        half = .5*sig
        dg[k, 0, 0] = half*(dust + d*_dot(q, Kq) + pressure/a2)
        for i in range(3):
            cross = dust*v[k, i] + d*_dot(R[:, i], Kq) - pressure/a2*beta[i]
            dg[k, i+1, 0] = dg[k, 0, i+1] = half*cross
            for j in range(3):
                dQ[k, i, j] = sig*(flux[i,j] if boosted else _dot(flux[i], F[j]))
            for j in range(i+1):
                gij = gi[i, j] - beta[i]*(beta[j]/a2)
                value = half*(dust*(v[k, i]*v[k, j]) +
                              d*_dot(R[:, i], KR[:, j]) - pressure*gij)
                dg[k, i+1, j+1] = dg[k, j+1, i+1] = value
    return L, p, dQ, dg


@njit(cache=_CACHE, nogil=True)
def _mass(g, Q, w, coeff, sign):
    n = len(g)
    D, b, r = np.empty((n, 3, 3)), np.empty((n, 3)), np.empty(n)
    gi, beta = np.empty((3, 3)), np.empty(3)
    F, K = np.empty((3, 3)), np.empty((3, 3))
    for k in range(n):
        sig = sign[k]
        a2, d = _material(g[k], Q[k], w[k], coeff[k], sig, gi, beta, F, K)
        r[k] = 6.*sig*w[k]
        for i in range(3):
            for j in range(3):
                D[k, i, j] = ((3.*sig*w[k]/d)*g[k, i+1, j+1] + (sig*d/a2)*K[i, j])
            b[k, i] = _dot(D[k, i], beta)
    return D, b, r


@njit(cache=_CACHE, nogil=True)
def _kinematics(g, p, D, b, r):
    n = len(g)
    v = np.empty((n, 3))
    proper=np.empty(n)
    inv, beta = np.empty((3, 3)), np.empty(3)
    A, M = np.empty((3, 3)), np.empty((3, 3))
    rhs, x, u = np.empty(3), np.empty(3), np.empty(3)
    for k in range(n):
        if r[k] == 0. or not math.isfinite(r[k]):
            raise ValueError("zero weight has no inverse momentum map")
        a2, _ = _adm(g[k], inv, beta)
        alpha = math.sqrt(a2)
        gamma = g[k, 1:, 1:]
        for i in range(3):
            rhs[i] = (p[k, i] + (_dot(D[k, i], beta)-b[k, i]))/r[k]
            for j in range(3):
                A[i, j] = (alpha/r[k])*D[k, i, j]
        G = 1.
        for _ in range(16):
            for i in range(3):
                for j in range(3):
                    M[i, j] = A[i, j] + G*gamma[i, j]
            _inv(M, inv, True)
            for i in range(3):
                x[i] = _dot(inv[i], rhs)
            for i in range(3):
                u[i] = _dot(gamma[i], x)
            h = 1./(G*G) + _dot(x, u)
            slope = 1./(G*G*G)
            for i in range(3):
                slope += u[i]*_dot(inv[i], u)
            delta = h*(h-1.)/((math.sqrt(h)+1.)*slope)
            if abs(delta) <= 3.e-15*G:
                break
            G += delta
        # Proper velocity normalization preserves the timelike branch.
        for i in range(3):
            x[i] *= G
        for i in range(3):
            u[i] = _dot(gamma[i], x)
        norm = math.sqrt(1.+_dot(x, u))
        proper[k]=alpha/norm
        for i in range(3):
            v[k, i] = alpha*x[i]/norm-beta[i]
        s = -g[k, 0, 0]
        for i in range(3):
            u[i] = _dot(gamma[i], v[k]) + g[k, i+1, 0]
            s -= v[k, i]*(u[i]+g[k, i+1, 0])
        if not s > 0.:
            raise ValueError("material velocity is not timelike")
        residual2 = 0.
        for i in range(3):
            err = _dot(D[k, i], v[k]) + b[k, i] + (r[k]/proper[k])*u[i] - p[k, i]
            residual2 += err*err
        if not residual2 <= 1.e-20*(r[k]*r[k]+_dot(p[k], p[k])):
            raise ArithmeticError("momentum inversion lost accuracy")
    return v,proper


@njit(cache=_CACHE, nogil=True)
def _invert(g,p,D,b,r):
    return _kinematics(g,p,D,b,r)[0]


def evaluate(g, Q, v, w, coeff, sign, proper=None, heat=None):
    shape, inputs = _batch((g, Q, v, w, coeff, sign),
                          ((4, 4), (3, 3), (3,), (), (3,), ()))
    clock=np.empty(0) if proper is None else _flat(np.asarray(proper),shape,())
    e=np.empty(0) if heat is None else _flat(np.asarray(heat,dtype=float),shape,())
    L, p, dQ, dg = _evaluate(*inputs,clock,e)
    return (L.reshape(shape)[()], p.reshape(shape+(3,)),
            dQ.reshape(shape+(3, 3)), dg.reshape(shape+(4, 4)))


def mass_terms(g, Q, w, coeff, sign):
    shape, inputs = _batch((g, Q, w, coeff, sign),
                          ((4, 4), (3, 3), (), (3,), ()))
    D, b, r = _mass(*inputs)
    return D.reshape(shape+(3, 3)), b.reshape(shape+(3,)), r.reshape(shape)


def invert(g, p, D, b, r):
    shape, inputs = _batch((g, p, D, b, r), ((4, 4), (3,), (3, 3), (3,), ()))
    return _invert(*inputs).reshape(shape+(3,))


def kinematics(g,p,D,b,r):
    shape,inputs=_batch((g,p,D,b,r),((4,4),(3,),(3,3),(3,),()))
    v,h=_kinematics(*inputs)
    return v.reshape(shape+(3,)),h.reshape(shape)


def velocity(g, Q, p, w, coeff, sign):
    return invert(g, p, *mass_terms(g, Q, w, coeff, sign))
