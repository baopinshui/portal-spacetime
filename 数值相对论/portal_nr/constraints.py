"""Independent four-dimensional Einstein and wave gauge constraints.

All components are in the chart (tau,x,y,z). The antisymmetric last
pair of R_abij is always spatial. This projects out the second time
derivatives identically and avoids using the metric evolution kernel.
"""
import operator

import numpy as np

if __package__:
    from . import slicing
    from .geometry import metric, L
else:
    import slicing
    from geometry import metric, L


_A, _B = np.triu_indices(4)
_SLOT = np.empty((4, 4), dtype=int)
_SLOT[_A, _B] = _SLOT[_B, _A] = np.arange(10)
_M, _N = np.triu_indices(4, 1)
_BATCH = 4096


def _project(g, p, q):
    """g[4,4,n], p[deriv,4,4,n], q[deriv,deriv,10,n]. Return G^0_mu, inverse, Γ."""
    inv = np.linalg.inv(g.transpose(2, 0, 1)).transpose(1, 2, 0)
    # Lowered connection Γ_{a b c}, then Γ^a_{b c}.
    lower = .5*(p.swapaxes(0, 1) + p.transpose(1, 2, 0, 3) - p)
    upper = np.einsum('aln,lbcn->abcn', inv, lower)
    E = np.zeros((4, g.shape[-1]))
    m, n = _M, _N
    for i, j in ((1, 2), (1, 3), (2, 3)):
        # Six independent R_{m n i j}. Only mixed tau-space or spatial
        # derivatives of the covariant metric can appear here.
        R = .5*(q[n, i, _SLOT[m, j]] + q[m, j, _SLOT[n, i]]
                - q[n, j, _SLOT[m, i]] - q[m, i, _SLOT[n, j]])
        R += np.einsum('lan,lan->an', lower[:, m, j], upper[:, n, i])
        R -= np.einsum('lan,lan->an', lower[:, m, i], upper[:, n, j])

        def raised(a, b):
            wedge = inv[a, m]*inv[b, n] - inv[a, n]*inv[b, m]
            return np.einsum('an,an->n', wedge, R)

        E[0] -= raised(i, j)  # G^0_0 = -sum_{i<j} R^{ij}_{ij}
        E[i] += raised(0, j)  # G^0_i = sum_j R^{0j}_{ij}
        E[j] -= raised(0, i)
    return E, inv, upper


def _weights(axis, i):
    """One-sided first-difference weights for the two three-point formulas."""
    l, r = axis[i]-axis[i-1], axis[i+1]-axis[i]
    return r/((l+r)*l), l/((l+r)*r), 2/((l+r)*l), 2/((l+r)*r)


def _d1(w, l, c, r):
    return w[0]*(c-l)+w[1]*(r-c)


def _d2(w, l, c, r):
    return w[3]*(r-c)-w[2]*(c-l)


def _points(frame, tcov, dx, dy, dz, x, y, D, base, grad, a, b, c, variable=False,*,with_source=False,info=None):
    """One batch. Precomputed static values are 2D even on the full grid."""
    g = base[:, :, a, b]
    p = np.zeros((4, 4, 4, a.size))
    p[1:3] = grad[:, :, :, a, b]
    q = np.zeros((4, 4, 10, a.size))
    # Apply the same centered Hessian to background and perturbed metric.
    bg = base[_A, _B, a[:, None], b[:, None]].T

    def ref(i, j):
        return base[_A, _B, (a+i)[:, None], (b+j)[:, None]].T

    if variable:
        wx, wy = _weights(x, a), _weights(y, b)
        weights = (wx, wy, (.5/dz, .5/dz, 1/dz**2, 1/dz**2))
        q[1, 1] = _d2(wx, ref(-1,0), bg, ref(1,0))
        q[2, 2] = _d2(wy, ref(0,-1), bg, ref(0,1))
        q[1, 2] = q[2, 1] = _d1(wy, *(_d1(wx, ref(-1,j), ref(0,j), ref(1,j))
                                        for j in (-1,0,1)))
    else:
        q[1, 1] = (ref(1, 0) - 2*bg + ref(-1, 0))/(dx*dx)
        q[2, 2] = (ref(0, 1) - 2*bg + ref(0, -1))/(dy*dy)
        q[1, 2] = q[2, 1] = (ref(1, 1) - ref(1, -1) - ref(-1, 1) + ref(-1, -1))/(4*dx*dy)
    E0, _, Gamma0 = _project(g, p, q)

    center = frame[:, a, b, c]
    g += center[:10][_SLOT]
    p[0] = center[10:][_SLOT]
    ii = (a, b, c)
    steps = (dx, dy, dz)

    def stencil(axis, delta, second=None, delta2=0):
        loc = list(ii)
        loc[axis] = ii[axis]+delta
        if second is not None:
            loc[second] = ii[second]+delta2
        loc[2] = loc[2] % frame.shape[-1]
        return frame[(slice(0, 20 if second is None else 10), *loc)]

    d_center = []
    for axis, h in enumerate(steps):
        i = axis+1
        r, l = stencil(axis, 1), stencil(axis, -1)
        d = _d1(weights[axis], l, center, r) if variable else (r-l)/(2*h)
        p[i] += d[:10][_SLOT]
        q[i, 0] = q[0, i] = d[10:]
        if variable:
            q[i, i] += _d2(weights[axis], l[:10], center[:10], r[:10])
            d_center.append(d[:10])
        else:
            q[i, i] += (r[:10] - 2*center[:10] + l[:10])/(h*h)
        for k in range(axis):
            if variable:
                # Tensor-product D_i D_k. Both center weights can be nonzero.
                dk_l = _d1(weights[k],stencil(axis,-1,k,-1),l[:10],stencil(axis,-1,k,1))
                dk_r = _d1(weights[k],stencil(axis,1,k,-1),r[:10],stencil(axis,1,k,1))
                q[k+1, i] += _d1(weights[axis],dk_l,d_center[k],dk_r)
            else:
                q[k+1, i] += (stencil(axis, 1, k, 1) - stencil(axis, 1, k, -1)
                              - stencil(axis, -1, k, 1) + stencil(axis, -1, k, -1))/(4*h*steps[k])
            q[i, k+1] = q[k+1, i]

    E, inv, Gamma = _project(g, p, q)
    gauge = np.einsum('abn,labn->ln', inv, Gamma-Gamma0)
    if info and info.get('slicing'):
        alpha=1./np.sqrt(-inv[0,0])
        mu=slicing.weights(info,x[a],y[b])
        gauge+=inv[:,0]*(.25*mu*(alpha**2+inv[0,0]))
        gauge[1:]-=.5*mu*alpha*inv[1:,0]
    T = np.einsum('an,abn->bn', inv[0], tcov[:, a, b, c][_SLOT])
    if with_source:source=T.copy()
    # Tbar^0_0 = -rho0 in this ultrastatic chart. Evaluate on the material
    # side of each reference interface, including grid round-off.
    inside = (abs(x[a]) <= L+1.e-12) & (abs(y[b]) <= L+1.e-12)
    C, Z = np.cos(x[a[inside]]), np.cos(y[b[inside]])
    scale = L-C
    J, t = C/scale, C*Z/(D+scale*Z)
    T[0, inside] -= J + t - J*t
    residual=np.vstack((gauge, E-E0-T))
    return (residual,source) if with_source else residual


def _regions(x, y):
    """0 core, 1 within two local cells of a reference face, 2 exterior.

    These bands follow the initial rectangle, not either moving material.
    No ghost cells beyond the actual mesh are used.
    """
    def flags(axis):
        i = np.arange(len(axis))
        low = axis[np.maximum(i-2,0)]
        high = axis[np.minimum(i+2,len(axis)-1)]
        return ((low > -L+1.e-12) & (high < L-1.e-12),
                (low <= L+1.e-12) & (high >= -L-1.e-12))
    ix, nx = flags(x)
    iy, ny = flags(y)
    return np.where(ix[:,None] & iy, 0, np.where(nx[:,None] & ny, 1, 2))


def check(frame, tcov, info, stride=1,*,compiled=False):
    """Compute C^lambda and background-subtracted G^0_mu - T^0_mu.

    frame = [delta g, partial_tau delta g] with shape (20,nx,ny,nz).
    tcov = complete covariant T_ab with shape (10,nx,ny,nz), no volume
    factor. Components use row-wise upper-triangle order. The finite
    differences always use the original mesh spacing, including when
    sampling only every stride-th point. No stencil goes beyond the two
    nonperiodic x,y boundaries. z wraps around on the full ring.
    Maxima are absolute component maxima. Group RMS is sqrt(mean(sum_i r_i²))
    over sampled nodes, without volume weighting. The regional groups
    refer to the initial surfaces, with a two-cell band on each side.
    Empty regions report count 0 and None for their statistics.
    axes_xy overrides dx,dy and x0,y0 with nonuniform physical coordinates.
    Its subsampling is anchored to the interior node nearest the origin
    along each axis, so growing a collar does not shift the core probes.
    Three-point D2 is second order on smoothly graded grids and generally
    only first order at abrupt changes in grid spacing.
    """
    stride = operator.index(stride)
    if stride < 1:
        raise ValueError("Positive diagnostic stride required")
    if (frame.ndim != 4 or frame.shape[0] != 20 or min(frame.shape[1:]) < 3
            or tcov.shape != (10, *frame.shape[1:])):
        raise ValueError("Expected a 3D frame and stress tensor on the same centered grid")
    if frame.dtype != np.float64 or tcov.dtype != np.float64:
        raise TypeError("Constraints require host FP64 arrays")
    _, dx, dy, dz = info['spacing']
    _, x0, y0, _ = info['origin']
    nx, ny, nz = frame.shape[1:]
    D = float(info['D'])
    variable = 'axes_xy' in info
    if variable:
        x, y = (np.asarray(v,dtype=float) for v in info['axes_xy'])
        for axis, size in ((x,nx),(y,ny)):
            if (axis.shape != (size,) or not np.isfinite(axis).all()
                    or not (np.diff(axis)>0).all()):
                raise ValueError('grid axes must match the frame and increase strictly')
    else:
        x, y = x0 + dx*np.arange(nx), y0 + dy*np.arange(ny)
    base, grad = metric(x[:, None], y[None, :], D)
    regions = _regions(x, y)
    sizes = np.zeros(3, dtype=np.int64)
    regional_norm = np.zeros((3, 8))
    regional_max = np.zeros((3, 8))
    mx = np.zeros(8)
    norm = np.zeros(8)
    source2=0.
    ax = 1+int(np.argmin(abs(x[1:-1])))%stride if variable else 1
    ay = 1+int(np.argmin(abs(y[1:-1])))%stride if variable else 1
    shape = tuple((n+stride-1)//stride for n in (nx-1-ax, ny-1-ay, nz))
    count = int(np.prod(shape))
    if compiled:
        if __package__:from . import projection_residual
        else:import projection_residual
        field,full_source=projection_residual.collar(frame,tcov,info,probe=(ax,ay,stride))
    for lo in range(0, count, _BATCH):
        ids = np.arange(lo, min(lo+_BATCH, count))
        a, b, c = np.unravel_index(ids, shape)
        a, b, c = ax+a*stride, ay+b*stride, c*stride
        if compiled:
            residual,source=field[:,lo:lo+_BATCH],full_source[:,lo:lo+_BATCH]
        else:
            residual,source = _points(frame, tcov, dx, dy, dz, x, y, D, base, grad,
                               a, b, c, variable,with_source=True,info=info)
        source2+=float(np.einsum('ij,ij->',source,source))
        if not np.all(np.isfinite(residual)):
            raise FloatingPointError("Nonfinite Einstein or gauge residual")
        mx = np.maximum(mx, abs(residual).max(axis=1))
        norm += np.einsum('ij,ij->i', residual, residual)
        band = regions[a,b]
        for k in range(3):
            mask = band == k
            if not np.any(mask):
                continue
            part = residual[:,mask]
            sizes[k] += part.shape[1]
            regional_norm[k] += np.einsum('ij,ij->i', part, part)
            regional_max[k] = np.maximum(regional_max[k],abs(part).max(axis=1))
    report = dict(gauge_max=float(mx[:4].max()), gauge_rms=float(np.sqrt(norm[:4].sum()/count)),
                  constraint_max=float(mx[4:].max()), constraint_rms=float(np.sqrt(norm[4:].sum()/count)))
    # Same coordinate components and samples, including the static matter.
    # This dimensionless ratio is not a bound on the metric error.
    report.update(source_rms=float(np.sqrt(source2/count)),
                  constraint_over_source=float(np.sqrt(norm[4:].sum()/source2)) if source2>0 else None)
    for i in range(4):
        report[f'gauge{i}_max'] = float(mx[i])
        report[f'einstein{i}_max'] = float(mx[i+4])
    for k, name in enumerate(('core','interface','vacuum')):
        n = int(sizes[k])
        report[f'{name}_samples'] = n
        for field, sl in (('gauge',slice(4)), ('constraint',slice(4,8))):
            prefix = f'{field}_{name}'
            report[prefix+'_rms'] = float(np.sqrt(regional_norm[k,sl].sum()/n)) if n else None
            report[prefix+'_max'] = float(regional_max[k,sl].max()) if n else None
    return report


def face_residual(frame,tcov,info,stride=1):
    """Probe each nominal free surface using every normal node.

    Integrate the vector of signed Einstein constraints against a fixed C1
    test function on a strip of half-width pi/8. Also report the integral
    of its norm (no cancellations), the strip RMS and peak. These diagnostics
    use chart coordinates and coordinate widths, not invariant measures.
    """
    x,y=(np.asarray(v) for v in info['axes_xy'])
    _,dx,dy,dz=info['spacing']
    D=info['D']
    base,grad=metric(x[:,None],y[None,:],D)
    width=np.pi/8
    L=np.pi/2
    totals=np.zeros(4)
    peak=0.
    rays=0
    for normal,(a,b) in enumerate(((x,y),(y,x))):
        for sign in (-1,1):
            u=np.flatnonzero(abs(a-sign*L)<width)
            if u[0]<=0 or u[-1]>=len(a)-1:raise ValueError('surface quadrature needs a vacuum collar')
            v=np.flatnonzero(abs(b)<=L+1.e-12)[::stride]
            z=np.arange(0,frame.shape[-1],stride)
            w=.5*(a[u+1]-a[u-1])*(1.-((a[u]-sign*L)/width)**2)**2
            id1,id2=np.meshgrid(v,z,indexing='ij')
            id1,id2=id1.ravel(),id2.ravel()
            rays+=len(id1)
            chunk=max(1,_BATCH//len(u))
            for start in range(0,len(id1),chunk):
                r=slice(start,start+chunk)
                i=np.tile(u,len(id1[r]))
                j=np.repeat(id1[r],len(u))
                k=np.repeat(id2[r],len(u))
                if normal:i,j=j,i
                val=_points(frame,tcov,dx,dy,dz,x,y,D,base,grad,i,j,k,True)[4:].reshape(4,-1,len(u))
                mag=np.sqrt((val*val).sum(axis=0))
                peak=max(peak,float(mag.max()))
                totals+=np.array([np.sum((val@w)**2),np.sum((mag@w)**2),
                                  np.sum((mag*mag)@w),len(mag)*w.sum()])
    if not np.all(np.isfinite(totals)):raise FloatingPointError('nonfinite face constraints')
    return dict(face_signed_rms=float(np.sqrt(totals[0]/rays)),
                face_absolute_rms=float(np.sqrt(totals[1]/rays)),
                face_strip_rms=float(np.sqrt(totals[2]/totals[3])),face_peak=peak)
