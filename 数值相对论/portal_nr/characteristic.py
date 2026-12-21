"""Characteristic estimates for the two independent v4 material phases.

The spacetime coordinates are (tau, material labels in units of cell widths).
Write D=diag(1/(scale*h)), b=D Q^{-1}(beta+V), H=D B D. The inverse metric
has blocks -1/alpha^2, b/alpha^2, H. During each Lagrangian step the material
four-velocity is (1/sqrt(s),0). Rezoning can change the labels between steps.

For rest-frame sound bounded by c, the enclosing acoustic inverse metric is
g^{-1}+(1-c^{-2}) u u^T. Only the time-time entry changes, by a factor
mu=1+(c^{-2}-1)*alpha^2/s. For a unit label normal n the largest absolute
characteristic speed on this enclosing cone is bounded by the positive root
of mu*v^2-2*abs(b.n)*v-alpha^2*n.H.n=0. Replacing abs(b.n) by ||b|| and
n.H.n by tr(H) gives the multidimensional estimate used in elastic.cu.

This is a frozen bulk-wave bound. It does not bound free-surface growth
or prove stability for a spatial stencil and time integrator. The separate
light-cone threshold remains a hard check at each RK stage.
"""
import numpy as np


def envelope(B,coeff,lapse_sq,clock_sq,advection,inv_spacing,*,normal=None,exact=False):
    """NumPy reference for local rates (per unit tau) on the two cones.

    B is the positive definite strain matrix, coeff the diagonal of the
    dimensionless material tensor C. advection and inv_spacing are b and the
    diagonal of D in the module notation. A supplied normal is normalized.
    exact=True uses the exact maximum rest speed over all polarizations
    and directions. The coordinate bound can still overestimate wave speeds.
    """
    B,coeff,a2,s,b,d=(np.asarray(x,dtype=float) for x in
                      (B,coeff,lapse_sq,clock_sq,advection,inv_spacing))
    if (B.shape[-2:]!=(3,3) or any(x.shape[-1:]!=(3,) for x in (coeff,b,d)) or
        any(not np.isfinite(x).all() for x in (B,coeff,a2,s,b,d)) or
        any(np.any(x<=0) for x in (coeff,a2,s,d))):
        raise ValueError('invalid characteristic data')
    np.linalg.cholesky(B)
    j2=np.linalg.det(B)
    diag=B.diagonal(axis1=-2,axis2=-1)
    if exact:
        root=np.sqrt(coeff)
        ymax=np.linalg.eigvalsh(root[...,None,:]*B*root[..., :,None])[...,-1]
    else:
        # B C has the same positive spectrum as sqrt(C) B sqrt(C).
        ymax=np.minimum((diag*coeff).sum(-1),
                        (abs(B)*coeff[...,None,:]).sum(-1).max(-1))
    top=ymax+3*j2
    invmu=top/(top+6*np.sqrt(j2)*a2/s)
    if normal is None:
        adv2=(b*b).sum(-1)
        spatial=(d*d*diag).sum(-1)
    else:
        n=np.asarray(normal,dtype=float)
        if n.shape[-1:]!=(3,):raise ValueError('expected a wave normal')
        length=np.linalg.norm(n,axis=-1,keepdims=True)
        if not np.all(np.isfinite(length)&(length>0)):raise ValueError('invalid wave normal')
        n=n/length
        adv2=(b*n).sum(-1)**2
        spatial=np.einsum('...i,...ij,...j->...',d*n,B,d*n)
    light=np.sqrt(adv2)+np.sqrt(a2*spatial+adv2)
    sound=invmu*np.sqrt(adv2)+np.sqrt(invmu*(a2*spatial+invmu*adv2))
    return light,sound


def _summary(values,which,mesh):
    """Peak and concentration in the label grid. Count each phase separately."""
    if not np.isfinite(values).all() or values.min()<=0:
        raise FloatingPointError('invalid local Courant number')
    p,x,y,z=map(int,np.unravel_index(values.argmax(),values.shape))
    _,nx,ny,nz=values.shape
    peak=float(values[p,x,y,z])
    labels=mesh.info.get('ale_axes',(mesh.rx,mesh.ry))
    lo,hi=np.percentile(values,[50.,99.])
    # At 1/2 peak a nominal two-rate split would still have to update
    # these sites on the fast schedule. No halo or interpolation cost here.
    half=values>.5*peak
    hot=values>=.9*peak
    interior=np.count_nonzero(hot[:,1:-1,1:-1])
    detail=dict(peak=peak,phase=1-2*p,node=[x,y,z],
                reference_x_y_phi=[float(labels[0][x]),float(labels[1][y]),2*np.pi*z/nz],
                face_depth=min(x,nx-1-x,y,ny-1-y),
                p50=float(lo),p99=float(hi),above_half_peak=int(np.count_nonzero(half)),
                at_least_90pct_peak=int(np.count_nonzero(hot)),
                interior_90pct=int(interior),above_half_by_phase=[int(np.count_nonzero(a)) for a in half],
                peak_by_phase=[float(a.max()) for a in values])
    if which is not None:
        quad=int(which[p,x,y,z])
        detail.update(quad=quad,edge_signs=[1 if quad&(1<<i) else -1 for i in range(3)])
    return detail


def diagnostics(s):
    """Read a completed solver stage, including legacy light-only buffers."""
    fields=s.buf[48:51]
    if hasattr(fields,'get'):fields=fields.get()
    if fields.ndim!=5 or fields.shape[0] not in (1,3) or fields.shape[1]!=2:
        raise ValueError('expected v4 material Courant buffers')
    light=fields[0]
    detail=dict(nodes=int(light.size))
    result=dict(material_cfl_detail=detail)
    lightquad=None
    if len(fields)==3:
        sound,codes=fields[1:]
        if (not np.all((codes>=0)&(codes<64)&(codes==np.floor(codes))) or
                np.any(sound>light*(1.+16*np.finfo(float).eps))):
            raise FloatingPointError('inconsistent acoustic Courant diagnostic')
        packed=codes.astype(np.uint8)
        lightquad=packed&7
        detail['acoustic']=_summary(sound,packed>>3,s.mesh)
        result['material_acoustic_courant']=detail['acoustic']['peak']
    detail['light']=_summary(light,lightquad,s.mesh)
    return result
