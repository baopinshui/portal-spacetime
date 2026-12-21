"""CPU chart exchange for a scalar and a contravariant spatial vector.

Coordinates and padded cell-centered storage are shared with exterior.py.
Only the elliptic *correction* has homogeneous Dirichlet data in the static
guard. Neither the evolved state nor its physical outer boundary is modified
by this module.
"""
from types import SimpleNamespace

import numpy as np
from numba import njit, prange

if __package__:
    from . import blocks, cartesian
else:
    import blocks, cartesian

# Numba embeds the import name in cached code but not the cache key.
# Restrict caching to the production CLI to allow package imports too.
_CACHE = not __package__


@njit(cache=_CACHE, parallel=True, nogil=True)
def _clear(field, zero):
    for p in prange(len(zero)):
        for c in range(4):
            field[c, zero[p]] = 0.


@njit(cache=_CACHE, parallel=True, nogil=True)
def _halo(field, dst, src):
    for p in prange(len(dst)):
        for c in range(4):
            field[c, dst[p]] = field[c, src[p]]


@njit(cache=_CACHE, parallel=True, nogil=True)
def _transfer(out, dst, field, start, weights, sx, sy, period, transform):
    """Tensor-product cubic interpolation. No full 64-index gather arrays."""
    for p in prange(len(dst)):
        base = start[p]
        z = base % period if period else 0
        k1 = 1 - period if z+1 >= period else 1
        k2 = 2 - period if z+2 >= period else 2
        k3 = 3 - period if z+3 >= period else 3
        a, b, c, d = weights[p, 2]
        target = dst[p]
        for m in range(4):
            value = 0.
            for i in range(4):
                row = 0.
                for j in range(4):
                    r = base + i*sx + j*sy
                    row += weights[p, 1, j]*(a*field[m, r] + b*field[m, r+k1] +
                                             c*field[m, r+k2] + d*field[m, r+k3])
                value += weights[p, 0, i]*row
            out[m, target] = value
        if len(transform):
            x, y, zvec = out[1, target], out[2, target], out[3, target]
            for i in range(3):
                out[i+1, target] = (transform[p, i, 0]*x + transform[p, i, 1]*y +
                                    transform[p, i, 2]*zvec)


class _Transfer:
    def __init__(self, dst, stencil, sx, sy, period=0, J=None):
        start, weights = stencil
        # J differentiates donor coordinates wrt recipient coordinates.
        # V^i_recipient = (J^-1)^i_j V^j_donor for a spatial vector.
        transform = np.empty((0, 3, 3)) if J is None else np.linalg.inv(J)
        self.args = (np.ascontiguousarray(start, np.int32), np.ascontiguousarray(weights),
                     sx, sy, period, np.ascontiguousarray(transform))
        self.dst = np.ascontiguousarray(dst, np.int32)

    def __call__(self, out, field):
        if len(self.dst):
            _transfer(out, self.dst, field, *self.args)


def _cartesian_transfer(level, dst, sheet, xyz, *, inside=False, J=None):
    return _Transfer(dst, level.stencil(sheet, xyz, inside=inside),
                     level.w**2, level.w, J=J)


def _owned(q, cut):
    """Assign overlap quadrature to Cartesian grids from d=cut onwards."""
    i, j = np.where((abs(q.x[:, None]) >= cartesian.L) |
                    (abs(q.y[None, :]) >= cartesian.L))
    _, X, Y, Z, _ = cartesian.forward(q.x[i], q.y[j], 0., q.D)
    owned = np.ones((q.nx, q.ny), bool)
    owned[i, j] = np.hypot(np.hypot(X, Y)-q.D, Z) < cut
    return owned


class ProjectionAtlas:
    """Build once for a fixed mesh, reuse throughout the elliptic solve.

    `sites` are the noncovered Cartesian evolution indices, including the
    outer guard. Together with `collar_owned` they partition the domain for
    diagnostics (multiply by the proper cell volumes). For the solve use
    `active` and `collar_active` instead. They include both sides of the
    overlap, excluding prescribed cells and two layers adjoining the guard.
    """
    def __init__(self, q):
        self.shape = q.shape
        self.collar_active = np.zeros(q.shape, bool)
        self.levels = self.sites = self.active = ()
        self._inner, self._halos, self._zero, self._outgoing = [], [], [], []
        self._restrict = self._coarse = None
        spec = q.info.get('atlas')
        if not spec:
            # guard_peak monitors the outer three rows on each side.
            self.collar_active[5:-5, 5:-5] = True
            self.collar_owned = np.zeros(q.shape[:2], bool)
            self.collar_owned[1:-1, 1:-1] = True
            return

        self.collar_active[1:-1, 1:-1] = True
        self.collar_owned = _owned(q, spec['cut'])
        support=None
        if q.info.get('adm_transfer'):
            # A fine child added in the next epoch uses 4^3 coarse
            # donors. Two *fine* layers do not protect the monitored
            # exterior on that stencil. Keep the correction on the
            # potentially disturbed tube, on both charts and both levels.
            support=min(spec['front']-4*spec['h'],
                        max(spec['cut']+spec['h'],q.info['exterior_until']+np.pi/2))
            self.collar_active[~_owned(q,support)]=False
            q.info['projection_support']=float(support)
        base = blocks.Level(spec, q.D)
        self.levels = (base,)
        if spec['fine']:
            self.levels += (blocks.Level(spec, q.D, True),)
        # Exchange must depend only on the current iterate's free values.
        # Exclude the prescribed edge from the cubic donor grid even on
        # sparse meshes, retaining the full array's y stride.
        inner = SimpleNamespace(x=q.x[1:-1], y=q.y[1:-1], ny=q.ny,
                                D=q.D, c=q.c, dz=q.dz)
        for level in self.levels:
            sheet, xyz, distance, live, donor = level.regions()
            self.sites += (level.interior[live],)
            free = distance < (spec['front']-2*level.h if support is None else support)
            active = np.zeros(level.N, bool)
            active[level.interior[live & free]] = True
            self.active += (active,)
            keep, start, weights, J = blocks.from_collar(inner, sheet[donor], xyz[donor])
            if not keep.all():
                raise ValueError('missing elliptic collar donor')
            nz = q.c.nz
            start += (q.ny+1)*nz
            self._inner.append(_Transfer(level.interior[donor], (start, weights),
                                         q.ny*nz, nz, nz, J))
            dst, src, miss, s, r = level.halo()
            zero = level.interior[~free | (distance < spec['cut']-2*spec['h'])]
            if not level.fine:
                zero = np.concatenate((zero, miss))
                if spec['fine']:
                    take = level.covered[level.interior//level.w**3] & (distance >= spec['cut']) & free
                    self._restrict = _cartesian_transfer(self.levels[1], level.interior[take],
                                                         sheet[take], xyz[take], inside=True)
            elif len(miss):
                self._coarse = _cartesian_transfer(base, miss, s, r)
            self._halos.append((dst, src))
            self._zero.append(zero)

        # Assign each prescribed collar edge point to the finest donor
        # containing it. The Cartesian halo encodes the two banks of the cut.
        i, j = blocks.edge(q)
        k = np.arange(q.c.nz)
        i, j, k = (a.ravel() for a in np.broadcast_arrays(i[:, None], j[:, None], k))
        edge = (i*q.ny+j)*q.c.nz + k
        sheet, X, Y, Z, J = cartesian.forward(q.x[i], q.y[j], q.z[k], q.D)
        xyz = np.column_stack((X, Y, Z))
        left = np.ones(len(edge), bool)
        for layer in reversed(range(len(self.levels))):
            level = self.levels[layer]
            use = left & (level.lookup(sheet, xyz) >= 0)
            if use.any():
                self._outgoing.append((layer, _cartesian_transfer(level, edge[use], sheet[use],
                                                                  xyz[use], J=J[use])))
            left[use] = False
        if left.any():
            raise ValueError('incomplete Cartesian support for the elliptic collar edge')

    def empty(self, n=4, dtype=np.float64):
        """A zero initial guess, one component-major padded array per level."""
        return tuple(np.zeros((n, level.N), dtype) for level in self.levels)

    def unpack(self, values):
        """Expand an exterior snapshot into padded arrays, leaving halos zero."""
        if values is None and not self.levels:
            return ()
        if values is None or values.ndim != 2 or values.shape[1] != sum(l.volume for l in self.levels):
            raise ValueError('invalid packed exterior shape')
        fields = self.empty(values.shape[0], values.dtype)
        start = 0
        for level, field in zip(self.levels, fields):
            field[:, level.interior] = values[:, start:start+level.volume]
            start += level.volume
        return fields

    def pack(self, fields):
        """Return interiors in exterior.snapshot order, or None without a grid."""
        if len(fields) != len(self.levels):
            raise ValueError('wrong number of exterior levels')
        if not fields:
            return None
        out = np.empty((fields[0].shape[0], sum(l.volume for l in self.levels)), fields[0].dtype)
        start = 0
        for level, field in zip(self.levels, fields):
            if field.shape != (out.shape[0], level.N):
                raise ValueError('invalid padded exterior shape')
            out[:, start:start+level.volume] = field[:, level.interior]
            start += level.volume
        return out

    def exchange(self, collar, fields):
        """Refresh all prescribed values in place. Only the four potentials."""
        if collar.shape not in ((4, *self.shape), (4, np.prod(self.shape))) or not collar.flags.c_contiguous:
            raise ValueError('expected a contiguous four-component collar')
        if len(fields) != len(self.levels) or any(f.shape != (4, l.N) for f, l in zip(fields, self.levels)):
            raise ValueError('expected four-component padded exteriors')
        if collar.dtype not in (np.float32, np.float64) or any(f.dtype != collar.dtype for f in fields):
            raise TypeError('potentials must share a floating-point dtype')
        if not self.levels:
            u = collar.reshape(4, *self.shape)
            u[:, :5] = u[:, -5:] = 0.
            u[:, :, :5] = u[:, :, -5:] = 0.
            return
        u = collar.reshape(4, -1)
        for transfer, field, zero in zip(self._inner, fields, self._zero):
            _clear(field, zero)
            transfer(field, u)
        if self._restrict:
            self._restrict(fields[0], fields[1])
        for field, plan in zip(fields, self._halos):
            _halo(field, *plan)
        if self._coarse:
            self._coarse(fields[1], fields[0])
        for layer, transfer in self._outgoing:
            transfer(u, fields[layer])
