"""Keep nodal canonical momentum when v7 adds gravity planes.

The material labels, deformed positions and oriented edge quadrature must
stay fixed during both changes to the sampled metric.  For those fixed
data, transport_p needs just s, alpha^2, u_i and gamma_ij from the donor.
The destination solver supplies the identical elastic coefficients.
"""
from copy import copy
import numpy as np

if __package__:
    from . import ale
else:
    import ale


def capture(s):
    """Copy the two contiguous ranges before releasing the old solver."""
    return s.buf[42:43].get(),s.buf[56:66].get()


def checkpoint(q,old,state):
    """Reconstruct the missing donor cache on a restart, before remap.

    Use the original metric sampling rule, including v6 component sampling
    for a first migration.  No second Solver or time integration is needed.
    The ALE cache stores (gamma, beta^i, alpha^2) at each actual particle.
    """
    src=copy(q)
    src.info=old
    src.x,src.y=map(np.asarray,old['axes_xy'])
    src.ox,src.oy=old['offset'][:2]
    src.nx,src.ny=len(src.x),len(src.y)
    src.shape=(src.nx,src.ny,q.c.nz)
    U,m=state['metric'],state['material']
    if U.shape!=(20,*src.shape) or m.shape!=(6,2,*q.body):
        raise ValueError('invalid donor mesh for rim momentum transfer')
    axes=ale.labels(src)
    coef=ale.coefficients(src)
    speed=np.zeros(q.mx-1),np.zeros(q.my-1)
    encoded=ale._adm_source(src,U) if old.get('adm_transfer') else None
    clock=np.empty((1,2,*q.body))
    fields=np.empty((10,2,*q.body))
    for ph in range(2):
        cache,_=ale._phase(src,U,m,axes,coef,ph,speed,encoded=encoded)
        a2,bx,by,bz,xx,xy,xz,yy,yz,zz=fields[:,ph].reshape(10,-1)
        fields[4:,ph].reshape(6,-1)[:]=cache[:,:6].T
        a2[:]=cache[:,15]
        x,y,z=m[3:,ph].reshape(3,-1)+cache[:,12:15].T
        bx[:]=xx*x+xy*y+xz*z
        by[:]=xy*x+yy*y+yz*z
        bz[:]=xz*x+yz*y+zz*z
        clock[0,ph].reshape(-1)[:]=a2-(x*bx+y*by+z*bz)
        del cache
    if not (np.isfinite(fields).all() and np.isfinite(clock).all() and clock.min()>0.):
        raise FloatingPointError('invalid donor clock for rim momentum transfer')
    return clock,fields


def transfer(s,donor):
    """Solve the destination Legendre map against the same donor each time."""
    clock,fields=donor
    s.buf[42:43].set(clock)
    s.buf[56:66].set(fields)
    report=s.projected_velocity()
    s.M[3:]=s.Macc[:3]
    return report
