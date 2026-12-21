"""Independent CPU null-ray and clock audit of a local impact NPZ archive.

Laboratory T=ct in metres is the independent variable. Advance *all four*
covariant momenta plus position and affine parameter. The null condition is
used only at launch. No resets at saved frames or projection on the cone.
"""
import argparse
import json
import numpy as np


def _hermite(u):
    """Value and derivative weights on endpoint values and unit-interval slopes."""
    r = 1. - u
    return np.array([[r*r*(1.+2.*u), u*r*r, u*u*(3.-2.*u), -u*u*r],
                     [-6.*u*r, r*(1.-3.*u), 6.*u*r, u*(3.*u-2.)]])


def _axis(n):
    """Shared nodal slopes from centered or one-sided local polynomials."""
    if n < 4:
        raise ValueError("need four spatial samples per axis")
    width = min(n, 5)
    slopes = np.zeros((n, n))
    for i in range(n):
        j = min(max(0, i-width//2), n-width)
        rows = (np.arange(j, j+width)-i)**np.arange(width)[:, None]
        slopes[i, j:j+width] = np.linalg.solve(rows, np.eye(width)[1])
    cells = []
    for i in range(n-1):
        j = max(0, min(i-width//2, n-width))
        end = min(n, j+width+1)
        matrix = np.zeros((4, end-j))
        matrix[0, i-j] = matrix[2, i+1-j] = 1.
        matrix[1::2] = slopes[i:i+2, j:end]
        cells.append((slice(j, end), matrix))
    return cells


def _index(x, nodes):
    if not (nodes[0] <= x <= nodes[-1]):
        raise ValueError("sample outside recorded time span")
    return min(int(np.searchsorted(nodes, x, side="right"))-1, len(nodes)-2)


class Archive:
    def __init__(self, xyz0, dx, t, g, gt):
        self.xyz0, self.dx = np.asarray(xyz0, dtype=float), float(dx)
        self.t = np.asarray(t, dtype=float)
        self.g, self.gt = np.asarray(g), np.asarray(gt)
        if (self.xyz0.shape != (3,) or not self.dx > 0. or self.t.ndim != 1
                or len(self.t) < 2 or not np.all(np.diff(self.t) > 0.)
                or self.g.ndim != 6 or self.g.shape != self.gt.shape
                or self.g.shape[-2:] != (4, 4) or self.g.shape[0] != len(self.t)):
            raise ValueError("invalid common impact archive")
        self.axes = [_axis(n) for n in self.g.shape[1:4]]

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as z:
            return cls(*(z[key] for key in ("xyz0", "dx", "t", "g", "gt")))

    def _stencil(self, x):
        grid = (x - self.xyz0)/self.dx
        slices, w = [], []
        for coord, cells in zip(grid, self.axes):
            if not 0. <= coord <= len(cells):
                raise ValueError(f"ray outside spatial archive at {x}")
            j = min(int(coord), len(cells)-1)
            segment, matrix = cells[j]
            slices.append(segment)
            w.append(_hermite(coord-j) @ matrix)
        wx, wy, wz = w
        weights = np.empty((4, wx.shape[1], wy.shape[1], wz.shape[1]))
        weights[:2] = wx[:, :, None, None]*wy[0, None, :, None]*wz[0, None, None, :]
        weights[2] = wx[0, :, None, None]*wy[1, None, :, None]*wz[0, None, None, :]
        weights[3] = wx[0, :, None, None]*wy[0, None, :, None]*wz[1, None, None, :]
        weights[1:] /= self.dx
        return tuple(slices), weights.reshape(4, -1)

    def _endpoints(self, j, x):
        slices, weights = self._stencil(x)
        values = np.empty((4, 4, 16))
        for k, (array, i) in enumerate(((self.g, j), (self.gt, j),
                                        (self.g, j+1), (self.gt, j+1))):
            patch = array[(i,) + slices].reshape(-1, 16)
            # Remove the spatial constant before applying derivative rows.
            # A constant flat metric then gives exactly zero gradients.
            anchor = patch[0].astype(float, copy=False)
            values[k] = weights @ (patch-anchor)
            values[k, 0] += anchor
        return values

    def sample(self, t, x, *, interval=None):
        """Return g and dg[mu,:,:] from exactly the same C1 interpolant."""
        j = _index(t, self.t) if interval is None else interval
        dt = self.t[j+1] - self.t[j]
        u = (t-self.t[j])/dt
        h = _hermite(u)
        data = self._endpoints(j, x)
        # Interpolate the difference to avoid subtracting large equal
        # metric entries when differentiating almost stationary fields.
        start = data[0].copy()
        data[0] = 0.
        data[2] -= start
        data[1::2] *= dt
        value = start + (h[0] @ data.reshape(4, -1)).reshape(4, 16)
        g = value[0].reshape(4, 4).copy()
        value[0] = (h[1] @ data[:, 0])/dt
        return g, value.reshape(4, 4, 4)


def _inverse(g):
    inv = np.linalg.inv(g)
    if not (inv[0, 0] < 0. and g[1, 1] > 0. and
            g[1, 1]*g[2, 2] > g[1, 2]**2 and np.linalg.det(g[1:, 1:]) > 0.):
        raise ValueError("interpolated metric lost spacelike slices")
    return inv


def _launch(archive, x):
    """Coordinate direction +z, unit frequency in the ADM normal frame."""
    g, _ = archive.sample(archive.t[0], x)
    inv = _inverse(g)
    a, b, c = g[3, 3], g[0, 3], g[0, 0]
    disc = b*b - a*c
    if not disc > 0.:
        raise ValueError("no null direction in the requested coordinate plane")
    speed = -c/(np.sqrt(disc)+b) if b > 0. else (np.sqrt(disc)-b)/a
    if not speed > 0.:
        raise ValueError("no future-directed +z launch")
    k = np.array([1., 0., 0., speed])*np.sqrt(-inv[0, 0])
    return np.r_[x, g @ k, 0.]


def _rhs(archive, t, state, interval=None):
    g, dg = archive.sample(t, state[:3], interval=interval)
    inv = _inverse(g)
    p = state[3:7]
    k = inv @ p
    if not k[0] > 0.:
        raise ArithmeticError("ray lost future time orientation")
    rhs = np.empty(8)
    rhs[:3] = k[1:]
    rhs[3:7] = .5*(dg @ k) @ k
    rhs[7] = 1.
    rhs /= k[0]
    frequency = k[0]/np.sqrt(-inv[0, 0])
    return rhs, frequency, (p @ k)/frequency**2


class Ray:
    """Fixed RK4 grid independent of the archived time and spatial knots."""

    def __init__(self, archive, steps, start=None):
        if steps < 1:
            raise ValueError("need positive number of timesteps")
        t0, t1 = archive.t[[0, -1]]
        self.t = np.linspace(t0, t1, steps+1)
        self.y = np.empty((steps+1, 8))
        self.dy = np.empty_like(self.y)
        self.omega, self.null = np.empty(steps+1), np.empty(steps+1)
        if start is None:
            start = np.array([0., np.sqrt(3.)+.005, -.5*(t1-t0)])
        self.y[0] = _launch(archive, np.asarray(start, dtype=float))
        for i, t in enumerate(self.t):
            z = self.y[i]
            self.dy[i], self.omega[i], self.null[i] = _rhs(archive, t, z)
            if i == steps:
                break
            dt = self.t[i+1]-t
            h = .5*dt
            a = self.dy[i]
            b = _rhs(archive, t+h, z+h*a)[0]
            c = _rhs(archive, t+h, z+h*b)[0]
            d = _rhs(archive, self.t[i+1], z+dt*c)[0]
            self.y[i+1] = z + (dt/6.)*(a+2.*(b+c)+d)
        if not np.all(np.diff(self.y[:, 7]) > 0.):
            raise ArithmeticError("nonmonotonic affine clock")

    def at(self, t):
        j = _index(t, self.t)
        dt = self.t[j+1]-self.t[j]
        h = _hermite((t-self.t[j])/dt)[0]
        return h[::2] @ self.y[j:j+2] + dt*(h[1::2] @ self.dy[j:j+2])

    def crossing(self):
        """First -z to +z crossing, interpolated within a completed step."""
        hits = np.flatnonzero((self.y[:-1, 2] < 0.) & (self.y[1:, 2] >= 0.))
        if not hits.size:
            return None
        j = hits[0]
        dt = self.t[j+1]-self.t[j]
        z0, z1 = self.y[j:j+2, 2]
        a, b = dt*self.dy[j:j+2, 2]
        roots = np.roots([2.*(z0-z1)+a+b, 3.*(z1-z0)-2.*a-b, a, z0])
        valid = [q.real for q in roots if abs(q.imag) < 1.e-12 and 0. <= q.real <= 1.]
        if z1 == 0.:
            valid.append(1.)
        return float(self.t[j]+dt*min(valid))


def _seams(archive, ray):
    jumps = np.zeros(4)
    for j, t in enumerate(archive.t[1:-1], 1):
        state = ray.at(t)
        a, da = archive.sample(t, state[:3], interval=j-1)
        b, db = archive.sample(t, state[:3], interval=j)
        fa, wa, _ = _rhs(archive, t, state, j-1)
        fb, wb, _ = _rhs(archive, t, state, j)
        jumps = np.maximum(jumps, [np.max(abs(a-b)), np.max(abs(da-db)),
                                   np.max(abs(fa-fb)), abs(wa-wb)])
    # A C1 interpolant alone cannot rule out bad data between frames.
    # Also compare the saved increment with the endpoint-rate trapezoid
    # at a *fixed* spatial point near the ray in each interval.
    defect, rate = 0., 0.
    for j, dt in enumerate(np.diff(archive.t)):
        x = ray.at(archive.t[j]+.5*dt)[:3]
        v, a, w, b = archive._endpoints(j, x)[:, 0]
        mismatch = float(np.max(abs((w-v)-.5*dt*(a+b))))
        defect = max(defect, mismatch)
        rate = max(rate, mismatch/dt)
    return dict(interior_knots=len(archive.t)-2, metric_jump=float(jumps[0]),
                derivative_jump=float(jumps[1]), rhs_jump=float(jumps[2]),
                frequency_jump=float(jumps[3]), increment_defect=defect,
                rate_defect_per_m=float(rate))


def audit(path, steps=97, start=None):
    """Compare trajectories at h and h/2 on the same stored spacetime."""
    archive = path if isinstance(path, Archive) else Archive.load(path)
    a = Ray(archive, steps, start)
    b = Ray(archive, 2*steps, start)
    delta = a.y-b.y[::2]
    ca, cb = a.crossing(), b.crossing()
    return dict(steps=[steps, 2*steps], span_m=archive.t[[0, -1]].tolist(),
                xyz_initial=b.y[0, :3].tolist(), xyz_final=b.y[-1, :3].tolist(),
                z0_crossing_m=cb, crossing_difference_m=(
                    None if ca is None or cb is None else abs(ca-cb)),
                max_null_defect=[float(np.max(abs(r.null))) for r in (a, b)],
                max_position_difference_m=float(np.max(np.linalg.norm(delta[:, :3], axis=-1))),
                max_momentum_difference=float(np.max(abs(delta[:, 3:7]))),
                max_affine_difference_m=float(np.max(abs(delta[:, 7]))),
                max_frequency_difference=float(np.max(abs(a.omega-b.omega[::2]))),
                frequency_final=float(b.omega[-1]),
                min_dlambda_dT=float(np.min(b.dy[:, 7])),
                time_continuity=_seams(archive, b))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--steps", type=int, default=97)
    args = parser.parse_args()
    print(json.dumps(audit(args.path, args.steps), indent=2, allow_nan=False))
