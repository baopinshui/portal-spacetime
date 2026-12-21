"""Optional quadratic compression viscosity for the material heat step.

On a shortening edge, u is the closing speed and L the current length.
In the small-step limit the impulse is Cq dt (u/L) u times a reduced
mass and a dimensionless measure of non-affine compression. Accordingly
a resolved smooth flow loses little energy while a finite velocity jump
can generate finite heat per area and time as the mesh is refined.

Use as a separate step in impact_heat_wave. The heat budget is valid for
this impulse, not the superposition of several independently limited ones.
"""
import math

import numpy as np
from numba import njit

if __package__:
    from . import impact_heat_wave as wave, impact_material_jit as jit
else:
    import impact_heat_wave as wave, impact_material_jit as jit


_EPS = np.finfo(float).eps
_CACHE = not __package__


@njit(cache=_CACHE, nogil=True)
def impulses(x,v,alpha,mobility,dims,rate_dt,want_edges,period):
    """Same contract as impact_heat_wave._impulses. rate_dt = Cq * dt.

    The lapse in the grid crossing rate alpha/L cancels the one in
    u/alpha. 'v' is the coordinate velocity in the same units as 'x'.
    Neither inactive nodes nor adjacent phase/side arrays are coupled.
    """
    if not (math.isfinite(rate_dt) and rate_dt>=0.):
        raise ValueError('invalid compression interval')
    size=len(x)
    stride=(dims[1]*dims[2],dims[2],1)
    I=np.zeros_like(x)
    budget=np.zeros(size)
    edges=np.zeros((size if want_edges else 0,3,3))
    if rate_dt==0.:return I,budget,edges
    activation=np.zeros((size,3))
    load=np.zeros(size)
    ids=np.empty(6,np.int64)
    dx=np.empty((6,3))
    dv=np.empty((6,3))
    basis=np.empty((3,6))
    closing=np.empty(6)
    # Project each local normal velocity difference off the span of
    # spatial offsets. On a uniform line this gives half the second
    # difference. The projection also removes affine velocities when
    # the cell is oblique, strongly compressed or the fibres are bent.
    for i in range(size):
        if mobility[i]==0.:continue
        active=False
        for a in range(3):
            pos=(i//stride[a])%dims[a]
            ids[2*a]=i-stride[a] if pos else i
            ids[2*a+1]=i+stride[a] if pos+1<dims[a] else i
        az=i%dims[2]
        if period and dims[2]>1:
            if az==0:ids[4]=i+dims[2]-1
            if az+1==dims[2]:ids[5]=i-dims[2]+1
        for q in range(6):
            j=ids[q]
            if mobility[j]==0.:j=i
            ids[q]=j
            uncertainty=0.
            for k in range(3):
                d=x[j,k]-x[i,k]
                if k==2 and period and j!=i:
                    if q==4 and az==0:d-=period
                    if q==5 and az+1==dims[2]:d+=period
                dx[q,k]=basis[k,q]=d
                dv[q,k]=v[j,k]-v[i,k]
                uncertainty+=abs(d)*(abs(v[j,k])+abs(v[i,k]))
            closing[q]=-jit._dot(dx[q],dv[q])
            if closing[q]>32.*_EPS*uncertainty:active=True
            else:closing[q]=0.
        if not active:continue
        wave._orthonormal(basis)
        for q in range(6):
            c=closing[q]
            if c==0.:continue
            # c = u*L. Both endpoint stencils can see a shock. Use the
            # larger of their indicators, counting the edge only once.
            residual=c
            error=abs(c)
            for r in range(6):
                proj=jit._dot(basis[:,q],basis[:,r])
                residual+=proj*jit._dot(dx[q],dv[r])
                for k in range(3):
                    error+=abs(proj*dx[q,k])*(abs(v[i,k])+abs(v[ids[r],k]))
            if abs(residual)<=64.*_EPS*error:continue
            twice=2.*residual
            sensor=abs(twice)/(c+abs(c-twice))
            rate=rate_dt*sensor*c/jit._dot(dx[q],dx[q])
            j=ids[q]
            left=i if q%2 else j
            a=q//2
            extra=rate-activation[left,a]
            if extra>0.:
                activation[left,a]=rate
                load[i]+=extra
                load[j]+=extra

    # For one edge the transfer J = tau*u*n has budget tau*u^2.
    # Allocate it in proportion to the endpoint inverse mass bounds m.
    # Cauchy then gives m_i |I_i|² <= budget_i provided every vertex
    # satisfies sum_j (m_i+m_j)*tau_ij <= 1. The exponential factor
    # enforces this even if several compressed fibres meet at one node.
    d=np.empty(3)
    for i in range(size):
        for a in range(3):
            rate=activation[i,a]
            if rate==0.:continue
            periodic=period!=0. and a==2 and i%dims[2]+1==dims[2]
            j=i+1-dims[2] if periodic else i+stride[a]
            for k in range(3):
                d[k]=x[j,k]-x[i,k]
            if periodic:d[2]+=period
            c=0.
            for k in range(3):
                c+=d[k]*(v[i,k]-v[j,k])
            s=max(load[i],load[j])
            mass=1./(mobility[i]+mobility[j])
            tau=rate*(-math.expm1(-s)/s)*mass
            factor=tau*c/jit._dot(d,d)
            work=factor*c
            budget[i]+=work*(mass*mobility[i])
            budget[j]+=work*(mass*mobility[j])
            for k in range(3):
                J=-factor*d[k]
                I[i,k]+=J
                I[j,k]-=J
                if want_edges:edges[i,a,k]=J
    return I,budget,edges
