"""Verify the local calculations in 静止等大传送门_线性微扰.md. Run with Python + SymPy."""
from functools import lru_cache
from math import acos, cos, exp, isclose, pi, sin, sqrt

import sympy as S

t, s, theta, phi, R = S.symbols("t s theta phi R", real=True)
x = (t, s, theta, phi)
indices = range(4)


def ricci(g, dg):
    """Ricci and its first variation, for a diagonal background and arbitrary dg."""
    inv = S.diag(*(1/g[i, i] for i in indices))
    dinv = -inv * dg * inv

    @lru_cache(None)
    def gamma(i, j, k, order=0):
        def lower(m, a):
            return (m[a, j].diff(x[k]) + m[a, k].diff(x[j]) - m[j, k].diff(x[a])) / 2
        if order == 0:
            return inv[i, i]*lower(g, i)
        return inv[i, i]*lower(dg, i) + sum(dinv[i, a]*lower(g, a) for a in indices)

    @lru_cache(None)
    def component(i, j, order=0):
        return sum(
            gamma(k, i, j, order).diff(x[k]) - gamma(k, i, k, order).diff(x[j])
            + sum(gamma(k, k, a, n)*gamma(a, i, j, order-n)
                  - gamma(k, j, a, n)*gamma(a, i, k, order-n)
                  for a in indices for n in range(order+1))
            for k in indices)
    return component


def zero(expr):
    remainder = S.trigsimp(S.cancel(expr))
    assert remainder == 0, remainder


def check_breathing():
    b = S.Function("b")(t, s)
    z = S.cos(theta)
    r = R + b*z
    g = S.diag(-1, 1, b**2, r**2)
    ric = ricci(g, S.zeros(4))
    scalar = sum(ric(i, i)/g[i, i] for i in indices)
    F = 1/b + z/r
    Q = z*(1 - b.diff(s)**2 + b.diff(t)**2)/(b*r)
    wave = b.diff(s, 2) - b.diff(t, 2)
    expected = S.diag(-F*b.diff(s, 2) + Q, -F*b.diff(t, 2) - Q,
                      b**2*z*wave/r, r**2*wave/b)
    expected[0, 1] = expected[1, 0] = -F*b.diff(t, s)
    for i in indices:
        for j in range(i, 4):
            zero(ric(i, j) - g[i, j]*scalar/2 - expected[i, j])
    print("All 10 Einstein components for b(t,s) verified.")


def check_twist():
    b = S.Function("b")(s)
    r = R + b*S.cos(theta)
    A = [S.Function(f"A{i}")(*x[:3]) for i in range(3)]
    g = S.diag(-1, 1, b**2, r**2)
    dg = S.zeros(4)
    for i in range(3):
        dg[i, 3] = dg[3, i] = r**2*A[i]
    ric = ricci(g, dg)
    for i in range(3):
        # The variation of the inverse metric matters for the mixed component.
        mixed = (ric(i, 3, 1) - A[i]*ric(3, 3))/g[i, i]
        div = sum((b*r**3*(A[i].diff(x[j]) - A[j].diff(x[i]))
                   / (g[j, j]*g[i, i])).diff(x[j]) for j in range(3))
        zero(2*b*r*mixed + div)
    print("All 3 linear axial equations verified.")


def check_shear():
    # The two eigenvalues of the perturbed material tensor are fixed by its
    # trace and determinant. Solve their shifts to quadratic order in displacement.
    u, v, wi, wj, d, e = S.symbols("u v wi wj d e")
    # X^j = x^j + xi(t,x^i), d = xi_{,i}, e = xi_{,t}, u,v = n_i^2,n_j^2.
    H = S.Matrix([[u, S.sqrt(u*v)*d], [S.sqrt(u*v)*d, v*(1+d**2-e**2)]])
    du, dv = S.symbols("du dv")
    shifts = S.solve([du + dv - (H.trace()-u-v), v*du + u*dv - (H.det()-u*v)],
                     (du, dv))
    energy2 = (wi*du/(2*u) + wj*dv/(2*v)).subs(shifts)
    zero(energy2.diff(e, 2) + wj)
    zero(energy2.diff(d, 2) - v*(wj-wi)/(v-u))
    print("Shear coefficients verified from the strain eigenvalues.")


def example():
    radius, a = 2., .09
    h = 2*a/pi
    star = h*acos(a/(2*h))
    print(f"h = {h:.10f} m, s* = {star:.10f} m, s*/L = {star/a:.8f}")
    for fraction in [0., .2, .9, 1.1, 1.6, 2.]:
        for th in [0., .75, 1.45]:
            z = cos(th)
            q = fraction*star/h
            b = a - h*cos(q)
            r = radius + b*z
            k1 = -cos(q)/(h*b)
            k2 = -cos(q)*z/(h*r)
            k3 = (1-sin(q)**2)*z/(b*r)
            ws, wp = k1+k2, k2+k3
            assert ws < 0 and (wp > 0) == (fraction < 1)
            assert isclose(wp, cos(q)*z*(2*h*cos(q)-a)/(h*b*r), rel_tol=1e-12)
            if fraction == 0 and th == 0:
                print(f"W_s/C_G = {ws:.8f}, W_phi/C_G = {wp:.8f} (1/m^2)")
            if fraction < 1:
                for ratio in [.5, 2.]:
                    y = ratio**2
                    sp = y*(wp-ws)/((y-1)*wp)
                    ps = (wp-ws)/((y-1)*ws)
                    assert min(sp, ps) < 0 and max(sp, ps) > 1
                    if fraction == 0 and th == 0:
                        print(f"n_phi/n_s = {ratio}, squared speeds: {sp:.8f}, {ps:.8f}")
    # Integral at x=0, unit width and growth speed, zero initial velocity.
    for tau in [0., 1., 3., 5.]:
        integral = sum(exp(-.5*(i/100)**2+tau*(i/100)) for i in range(-1800, 1801))
        assert isclose(integral/(100*sqrt(2*pi)), exp(.5*tau**2), rel_tol=1e-13)
    print("Gaussian packet check passed.")


if __name__ == "__main__":
    check_breathing()
    check_twist()
    check_shear()
    example()
