"""Einstein diagnostics on the same physical probes before and after rim refinement.

The original transverse lattice defines only the probes and the averaging
width. Each run differentiates on its own actual mesh, including new points.
"""
import operator

import numpy as np

if __package__:
    from . import constraints
    from .geometry import L, metric
else:
    import constraints
    from geometry import L, metric


def _probes(axis, h, stride):
    """Keep original knots through two cells outside each reference face."""
    n = round(2*L/h)
    if abs(n*h-2*L) > 1.e-12:
        raise ValueError('original spacing must resolve the two rim faces')
    # For an odd number of intervals choose the negative of the two central
    # knots. Inserting a midpoint at zero must not shift the sampling phase.
    j = np.arange(-2, n+3)
    j = j[(j-n//2) % stride == 0]
    coordinates = (j-.5*n)*h
    ids = np.searchsorted(axis, coordinates-1.e-12)
    if (ids[0] < 1 or ids[-1] >= len(axis)-1
            or not np.allclose(axis[ids], coordinates, atol=1.e-12, rtol=0.)):
        raise ValueError('missing original rim probes or their difference stencil')
    return ids, (j > 2) & (j < n-2)


def _weak(field):
    """Tensor product of [1,2,1]/4 on the original probe lattice, at fixed z."""
    a = .25*(field[:-2]+2.*field[1:-1]+field[2:])
    return .25*(a[:, :-2]+2.*a[:, 1:-1]+a[:, 2:])


def _rms(values):
    v = values.reshape(-1, 4)
    return float(np.sqrt(np.einsum('ij,ij->', v, v)/len(v))) if len(v) else None


def common(frame, tcov, info, stride=2):
    """Compare equally weighted residuals at fixed collar coordinates.

    Input fields have the same meaning and FP64 layout as constraints.check.
    The core excludes the two *original* intervals next to each face. The
    interface is the remaining strip on either side of the initial rectangle,
    irrespective of current material positions. The weak statistic averages
    signed components before forming the norm. Its compact half-widths are
    stride*dx, stride*dy, with no padding or filtering in the periodic axis.
    Compare runs with the same nominal spacing, angular grid and stride.
    """
    stride = operator.index(stride)
    if stride < 1:
        raise ValueError('positive probe stride required')
    if frame.ndim != 4 or frame.shape[0] != 20 or tcov.shape != frame[:10].shape:
        raise ValueError('expected metric and covariant stress on the same grid')
    if frame.dtype != np.float64 or tcov.dtype != np.float64:
        raise TypeError('constraint fields require FP64')
    nx, ny, nz = frame.shape[1:]
    _, dx, dy, dz = info['spacing']
    x, y = (np.asarray(a, dtype=float) for a in info['axes_xy'])
    for a, size in ((x, nx), (y, ny)):
        if a.shape != (size,) or not np.all(np.diff(a) > 0.):
            raise ValueError('expected ordered axes matching the recorded frame')
    ix, inner_x = _probes(x, dx, stride)
    iy, inner_y = _probes(y, dy, stride)
    iz = np.arange(0, nz, stride)
    shape = (len(ix), len(iy), len(iz))
    count = int(np.prod(shape))
    D = info['D']
    base, grad = metric(x[:, None], y[None, :], D)
    field = np.empty((count, 8))
    gauge2 = 0.
    for start in range(0, count, constraints._BATCH):
        end = min(start+constraints._BATCH, count)
        i, j, k = np.unravel_index(np.arange(start, end), shape)
        residual, source = constraints._points(
            frame, tcov, dx, dy, dz, x, y, D, base, grad,
            ix[i], iy[j], iz[k], variable=True, with_source=True,info=info)
        if not np.isfinite(residual).all() or not np.isfinite(source).all():
            raise FloatingPointError('nonfinite common-probe diagnostic')
        field[start:end, :4] = residual[4:].T
        field[start:end, 4:] = source.T
        gauge2 += float(np.einsum('ij,ij->', residual[:4], residual[:4]))

    field = field.reshape(*shape, 8)
    core = inner_x[:, None] & inner_y[None, :]
    out = dict(samples=count, gauge_rms=float(np.sqrt(gauge2/count)),
               constraint_max=float(np.max(np.abs(field[..., :4]))))
    for name, mask in (('core', core), ('interface', ~core)):
        values = field[mask, :, :4]
        out[name+'_samples'] = int(mask.sum())*len(iz)
        out['constraint_'+name+'_rms'] = _rms(values)
    for prefix, data in (('', field), ('weak_', _weak(field))):
        err = _rms(data[..., :4])
        src = _rms(data[..., 4:])
        out[prefix+'constraint_rms'] = err
        out[prefix+'source_rms'] = src
        out[prefix+'constraint_over_source'] = err/src if src else None
    return out


def weighted(frame,tcov,info,*,padding=2,zstride=1):
    """Every transverse node in a fixed box, with trapezoidal coordinate weights.

    Include the inserted points as well as the protected original knots.
    This norm does not use physical volume; it tests mesh density bias.
    """
    _,dx,dy,dz=info['spacing']
    axes=x,y=tuple(np.asarray(a) for a in info['axes_xy'])
    zstride=operator.index(zstride)
    padding=operator.index(padding)
    if zstride<1 or padding<0:raise ValueError('invalid weighted probe range')
    widths=[]
    selection=[]
    fine=[]
    for a,h in zip(axes,(dx,dy)):
        limit=L+padding*h
        idx=np.flatnonzero(abs(a)<=limit+1.e-12)
        if (idx[0]<1 or idx[-1]>=len(a)-1 or
            max(abs(a[idx[0]]+limit),abs(a[idx[-1]]-limit))>1.e-12):
            raise ValueError('fixed box outside collar')
        selection.append(idx)
        gaps=np.diff(a[idx])
        widths.append(.5*(np.r_[0.,gaps]+np.r_[gaps,0.]))
        q=(a[idx]+L)/h
        fine.append(abs(q-np.rint(q))>1.e-9)
    depth=np.arange(0,frame.shape[-1],zstride)
    shape=(*map(len,selection),len(depth))
    D=info['D']
    base,grad=metric(x[:,None],y[None,:],D)
    sums=np.zeros((2,4))
    for start in range(0,int(np.prod(shape)),constraints._BATCH):
        ids=np.arange(start,min(start+constraints._BATCH,np.prod(shape)))
        i,j,k=np.unravel_index(ids,shape)
        error,source=constraints._points(frame,tcov,dx,dy,dz,x,y,D,base,grad,
                selection[0][i],selection[1][j],depth[k],True,with_source=True)
        w=widths[0][i]*widths[1][j]
        parts=fine[0][i]|fine[1][j]
        for bucket in (0,1):
            a=w*(parts==bucket)
            sums[bucket]+=[a.sum(),*((a*(v*v).sum(axis=0)).sum()
                                    for v in (error[4:],source,error[:4]))]
    if not np.isfinite(sums).all():raise FloatingPointError('nonfinite weighted samples')
    def report(total):
        if not total[0]:return None
        r,t,c=np.sqrt(total[1:]/total[0])
        return dict(constraint_rms=float(r),source_rms=float(t),gauge_rms=float(c),
                    constraint_over_source=float(r/t) if t else None)
    return dict(samples=int(np.prod(shape)),padding=padding,zstride=zstride,
                all=report(sums.sum(0)),original=report(sums[0]),inserted=report(sums[1]))
