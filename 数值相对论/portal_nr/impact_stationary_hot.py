"""v17 conservative elastic wave transport on one-edge thermal stencils.

A longer support requires the full ray walk. The device reports whether
that is needed during geometry setup, before any momentum is advanced.
"""
import math
import numpy as np
from numba import njit

if __package__:
    from .impact_stationary_device import cp,_module,_inverse
    from . import impact_material as mat
    from .impact_heat_wave import _phase_sum
else:
    from impact_stationary_device import cp,_module,_inverse
    import impact_material as mat
    from impact_heat_wave import _phase_sum


@njit(cache=not __package__,nogil=True)
def _gain(alpha,mobility,rate_dt,length):
    # Use the same CPU expm1 for matching the annular and multi-edge law.
    out=np.empty_like(alpha)
    for i in range(len(out)):
        out[i]=-math.expm1(-rate_dt*alpha[i]/length)/mobility[i]
    return out


def step(G,P,mass,bias,vol,X,dims,rate_dt,report,scale,period,length):
    """Return NotImplemented for general multi-edge or uncovered cells."""
    n=len(P)
    if n<8192 or dims[0]!=dims[1] or dims[2]<3 or not np.all(vol>0.):
        return NotImplemented
    if n!=2*int(np.prod(dims)) or bias.shape!=(n,3) or X.shape!=(n,3):
        raise ValueError('invalid wave state')
    def send(a):return cp.asarray(a,dtype=cp.float64,order='C')
    def empty(*s):return cp.empty((n,)+s,dtype=cp.float64)
    def run(name,*args):
        _module.get_function(name)(((n+127)//128,),(128,),(np.int32(n),*args))
    dg=send(G)
    D,b,r=map(send,mass)
    ds=send(scale)
    common=(np.int32(dims[0]),np.int32(dims[2]))
    X=X*scale
    period*=scale[2]
    alpha,mob,w,rows=empty(),empty(),empty(6),empty(3,8)
    stats=cp.empty((n,4),dtype=cp.int32)
    status=cp.zeros(1,dtype=cp.int32)
    run('stars',*common,np.float64(length),np.float64(period),ds,send(X),dg,D,r,
        send(vol),mob,alpha,w,rows,stats,status)
    code=int(status.get()[0])
    if code&1:raise ValueError('invalid thermal mobility')
    if code&2:raise ArithmeticError('collapsed material edge')
    if code&4:return NotImplemented
    gain=send(_gain(alpha.get(),mob.get(),rate_dt,length))
    v,h=_inverse(dg,P,D,b,r)
    load,modes=empty(),empty(3,5)
    run('loads',*common,gain,mob,w,rows,load)
    run('modes',*common,v,send(bias),ds,gain,w,rows,load,modes,stats)
    impulse,budget,edges=empty(3),empty(),empty(3,3)
    run('impulses',*common,w,rows,modes,impulse,budget,edges)
    rays,coarse,nrows,limited=stats.get().sum(axis=0)
    peak=float(load.get().max())
    report.update(rays=int(rays),coarse_rays=int(coarse),truncated_rays=0,rows=int(nrows),
                  limited_rows=int(limited),max_load=peak,min_multiplier=1./max(1.,peak))
    energy=budget.get()
    if not energy.any():return None

    # Keep the original host reduction trees for the conservation reports.
    I=impulse.get()
    edges=edges.get()
    torque=_phase_sum(np.cross(X,I))
    seam=edges[dims[2]-1::dims[2],2]
    torque-=np.cross([0.,0.,period],_phase_sum(seam))
    I*=scale
    edges*=scale
    momentum=_phase_sum(I)
    inv=1./vol
    work=energy*inv
    energy+=mat._dot(v.get(),I)
    I*=inv[:,None]
    cold=_inverse(dg,P+I,D,b,r)[1]
    heat,defect=empty(),empty()
    run('heating',dg,D,r,v,h,send(I),send(work),cold,heat,defect,status)
    code=int(status.get()[0])
    if code&1:raise ValueError('invalid spatial thermal metric')
    if code&2:raise ArithmeticError('invalid thermal momentum branch')
    if code&4:raise ArithmeticError('negative wave heating')
    if code&8:raise ArithmeticError('thermal momentum inversion lost accuracy')
    added=heat.get()
    report.update(heat_added=_phase_sum(vol*added).tolist(),peak_increment=float(added.max()),
                  damped_points=int(np.count_nonzero(added)),
                  energy_error=float(np.max(abs(_phase_sum(energy+vol*defect.get())))),
                  momentum_error=float(np.max(abs(momentum))),
                  angular_error=float(np.max(abs(torque))))
    return I,added,energy,edges

