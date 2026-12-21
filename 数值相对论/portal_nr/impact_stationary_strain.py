"""Directional collapse of the spatial metric on a stationary slice.

For a fixed coordinate tangent r, compare r.gamma.r to its value on the
reference slice, and measure -d_s log(r.gamma.r). Optimizing over all r
detects contraction even when an expanding transverse direction keeps
the volume element large. The rates are with respect to chart time.
"""
import math

import numpy as np
from numba import njit


@njit(inline='always')
def _spatial(A,i,j,k):
    return (A[i,j,k,1,1],A[i,j,k,2,2],A[i,j,k,3,3],
            .5*(A[i,j,k,1,2]+A[i,j,k,2,1]),
            .5*(A[i,j,k,1,3]+A[i,j,k,3,1]),
            .5*(A[i,j,k,2,3]+A[i,j,k,3,2]))


@njit(inline='always')
def _ldl(a,b,c,d,e,f):
    # LDL^T with unit lower triangle (d/a,e/a,z). Test the actual
    # pivots before each division. The same factor whitens both pencils.
    if not 0.<a<math.inf:
        raise ArithmeticError('nonpositive spatial metric in strain monitor')
    x,y=d/a,e/a
    b-=x*d
    if not 0.<b<math.inf:
        raise ArithmeticError('nonpositive spatial metric in strain monitor')
    f-=x*e
    z=f/b
    c-=y*e+z*f
    if not 0.<c<math.inf:
        raise ArithmeticError('nonpositive spatial metric in strain monitor')
    return x,y,z,a,b,c


@njit(inline='always')
def _largest(a,b,c,d,e,f):
    # Normalize first so the cubic invariants stay in range. For the
    # normalized traceless B with tr(B^2)=6, cos(3t)=det(B)/2.
    if not (math.isfinite(a) and math.isfinite(b) and math.isfinite(c) and
            math.isfinite(d) and math.isfinite(e) and math.isfinite(f)):
        raise ArithmeticError('nonfinite strain matrix')
    scale=max(abs(a),abs(b),abs(c),abs(d),abs(e),abs(f))
    if scale==0.:return 0.
    a,b,c,d,e,f=a/scale,b/scale,c/scale,d/scale,e/scale,f/scale
    mean=(a+b+c)/3.
    a-=mean
    b-=mean
    c-=mean
    p=math.sqrt((a*a+b*b+c*c+2.*(d*d+e*e+f*f))/6.)
    if p==0.:return scale*mean
    a,b,c,d,e,f=a/p,b/p,c/p,d/p,e/p,f/p
    r=.5*(a*(b*c-f*f)+d*(2.*e*f-c*d)-b*e*e)
    # Near repeated roots acos loses half the precision. Use
    # ||B^2 - 2I - r B||_F / sqrt(6) = sin(3t) instead.
    if abs(r)>.98:
        u=a*a+d*d+e*e-2.-r*a
        v=b*b+d*d+f*f-2.-r*b
        w=c*c+e*e+f*f-2.-r*c
        x=d*(a+b-r)+e*f
        y=e*(a+c-r)+d*f
        z=f*(b+c-r)+d*e
        s=math.sqrt((u*u+v*v+w*w+2.*(x*x+y*y+z*z))/6.)
        theta=math.atan2(s,r)
    else:
        theta=math.acos(r)
    return scale*(mean+2.*p*math.cos(theta/3.))


@njit(inline='always')
def _bound(basis,a,b,c,d,e,f):
    # Apply L^{-1} A L^{-T}, then the diagonal scaling D^{-1/2}.
    x,y,z,h,k,l=basis
    u,v=d-x*a,e-y*a
    b-=x*(d+u)
    f-=y*d+x*v
    c-=y*(e+v)
    w=f-z*b
    c-=z*(f+w)
    return _largest(a*h*h,b*k*k,c*l*l,u*h*k,(v-z*u)*h*l,w*k*l)


@njit(cache=not __package__)
def _measure(G,V,u,w,active):
    largest=0.
    rate=-math.inf
    low=fast=(-1,-1,-1)
    for i,j,k in np.ndindex(active.shape):
        if not active[i,j,k]:continue
        a,b,c,d,e,f=_spatial(G,i,j,k)
        _ldl(a,b,c,d,e,f)
        A,B,C,D,E,F=_spatial(u,i,j,k)
        x,y,z,h,p,q=_ldl(a+A,b+B,c+C,d+D,e+E,f+F)
        basis=x,y,z,1./math.sqrt(h),1./math.sqrt(p),1./math.sqrt(q)
        # 1 / lambda_max(gamma0,gamma) avoids subtracting nearly equal
        # roots when the shortest direction is approaching zero.
        value=_bound(basis,a,b,c,d,e,f)
        a,b,c,d,e,f=_spatial(V,i,j,k)
        A,B,C,D,E,F=_spatial(w,i,j,k)
        speed=_bound(basis,-a-A,-b-B,-c-C,-d-D,-e-E,-f-F)
        if not (0.<value<math.inf and math.isfinite(speed)):
            raise ArithmeticError('invalid directional strain or contraction')
        if value>largest:
            largest=value
            low=i,j,k
        if speed>rate:
            rate=speed
            fast=i,j,k
    if largest==0.:raise ValueError('empty strain monitor activity mask')
    return 1./largest,max(0.,rate),low,fast


def measure(G,V,u,w,active):
    """Report relative spatial eigenvalue and maximum contraction on active sites."""
    if (active.ndim!=3 or active.dtype!=np.bool_ or
            any(a.shape!=active.shape+(4,4) for a in (G,V,u,w))):
        raise ValueError('expected four metric fields and a 3D activity mask')
    small,rate,low,fast=_measure(G,V,u,w,active)
    return dict(min_relative_metric=small,max_contraction=rate,
                min_index=list(low),rate_index=list(fast))
