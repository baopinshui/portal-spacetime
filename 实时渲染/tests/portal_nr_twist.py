"""Linear axisymmetric Einstein twist on a local patch of the finite portal rim.
Uses only NumPy on CPU. Pass --cuda to also time the existing offline CuPy environment.
"""
import sys
from pathlib import Path
from time import perf_counter
import numpy as np

if "--cuda" in sys.argv:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"offline-rim"))
    from backend import cp
    kernel = cp.RawKernel(r'''
    extern "C" __global__ void step(double* old, const double* u,
                     const double* p, const double* q, const double* w, int nx, int ny) {
        int j=blockIdx.x*blockDim.x+threadIdx.x+1, i=blockIdx.y*blockDim.y+threadIdx.y+1;
        if(i>=nx-1 || j>=ny-1) return;
        int k=i*ny+j;
        double c = u[k];
        old[k]=2*c-old[k]+w[k]*(p[k]*(u[k+ny]-c)-p[k-ny]*(c-u[k-ny])
                              +q[k]*(u[k+1]-c)-q[k-1]*(c-u[k-1]));
    }''', "step")
    kernel.compile()


def solve(m, cuda):
    R, a = 2., .09
    h = 2*a/np.pi
    ns, nth, nt = 96*m, 64*m, 64*m
    ds, dth, dt = 2*a/ns, np.pi/nth, .030/nt
    s = np.linspace(-a, a, ns+1)[:, None]
    th = np.linspace(-np.pi/2, np.pi/2, nth+1)[None, :]
    b = a-h*np.cos(s/h)

    def weight(S, T):
        B = a-h*np.cos(S/h)
        return B/(R+B*np.cos(T))**3

    w = weight(s, th)
    p = weight(s+ds/2, th)/ds**2
    q = weight(s, th+dth/2)/(b*dth)**2
    factor = dt*dt/w
    u0 = np.maximum(1-(s**2+((a-h)*th)**2)/.016**2, 0.)**6
    inside = np.s_[1:-1, 1:-1]

    def add(u):
        xs = p[:-1, :]*np.diff(u, axis=0)
        xt = q[:, :-1]*np.diff(u, axis=1)
        return factor[inside]*(np.diff(xs, axis=0)[:, 1:-1] + np.diff(xt, axis=1)[1:-1, :])

    def energy(x, y):
        return .5*ds*dth*(np.sum(w*((x-y)/dt)**2) +
            np.sum(p[:-1, :]*np.diff(x, axis=0)*np.diff(y, axis=0)) +
            np.sum(q[:, :-1]*np.diff(x, axis=1)*np.diff(y, axis=1)))

    u1 = u0.copy()
    u1[inside] += .5*add(u0)
    E0 = energy(u0, u1)
    if cuda:
        old, cur, P, Q, W = map(cp.asarray, (u0, u1, p, q, factor))
        grid = ((nth+30)//32, (ns+6)//8)
        dims = (np.int32(ns+1), np.int32(nth+1))
        cp.cuda.Stream.null.synchronize()
        begin = perf_counter()
        for _ in range(nt-1):
            kernel(grid, (32, 8), (old, cur, P, Q, W, *dims))
            old, cur = cur, old
        cp.cuda.Stream.null.synchronize()
        elapsed = perf_counter()-begin
        old, cur = old.get(), cur.get()
    else:
        old, cur = u0, u1
        begin = perf_counter()
        for _ in range(nt-1):
            old[inside] = 2*cur[inside] - old[inside] + add(cur)
            old, cur = cur, old
        elapsed = perf_counter()-begin
    drift = abs(energy(cur, old)/E0-1)
    assert drift < 1.e-10
    print(f"{'CUDA' if cuda else 'NumPy'} {ns+1} x {nth+1}, {nt} steps: {1e3*elapsed:.3f} ms, "
          f"dE/E={drift:.3g}, center={cur[ns//2,nth//2]:.10f}", flush=True)
    return cur, w


if __name__ == "__main__":
    ref, _ = solve(1, False)
    prev, err = None, None
    gpu = "--cuda" in sys.argv
    for m in ([1, 2, 4, 8] if gpu else [1, 2, 4]):
        u, w = solve(m, gpu)
        if m == 1:
            assert np.max(np.abs(u-ref)) < 1.e-11
        if prev is not None:
            d = np.sqrt(np.sum(w[::2, ::2]*(prev-u[::2, ::2])**2))/m
            if err is not None:
                order = np.log2(err/d)
                print(f"self-convergence order {order:.5f}")
                assert 1.7 < order < 2.3
            err = d
        prev = u
