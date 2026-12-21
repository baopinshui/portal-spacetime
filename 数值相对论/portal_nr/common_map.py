"""Analytic C2 common-exterior map. All distances and times in one length unit.

Arrays from jets are indexed by point, then output (T,Z) and, for each
derivative, input (tau,w). X,Y are unchanged. A mouth centred at w=+W
moves towards -Z at speed v. The map is an atlas, not an update to matter.
See logs/common/geometric_notes.md for derivation and validity conditions.
"""
from math import isfinite, sqrt
import numpy as np


def jets(w, tau, W, l, v):
    """Return position (n,2), Jacobian (n,2,2), Hessian (n,2,2,2).

    The affine shoulders are exact including at |w|=l. A zero bridge
    width is outside this coordinate patch, and is never regularized.
    """
    w = np.asarray(w, dtype=np.float64)
    tau, W, l, v = map(float, (tau, W, l, v))
    if w.ndim != 1 or not np.isfinite(w).all():
        raise ValueError('w must be a finite 1D array')
    if not (all(map(isfinite, (tau,W,l,v))) and 0. <= v < 1. and 0. < l <= W and tau >= 0.):
        raise ValueError('require finite tau>=0, 0<l<=W, 0<=v<1')
    shift = v*tau
    delta = l-shift
    if delta <= 0.:
        raise ValueError('common bridge has no positive width')
    inv_g2 = (1.-v)*(1.+v)
    G = 1./sqrt(inv_g2)
    pos = np.empty((w.size,2),np.float64)
    J = np.empty((w.size,2,2),np.float64)
    H = np.zeros((w.size,2,2,2),np.float64)
    if v==0.:
        pos[:,0],pos[:,1] = tau,w
        J[...] = np.eye(2)
        return pos,J,H
    outer = abs(w)>=l
    if outer.any():
        y = w[outer]
        sign = np.sign(y)
        pos[outer,0] = G*(tau-v*(abs(y)-W))
        pos[outer,1] = G*(y-sign*shift)
        J[outer,0,0] = J[outer,1,1] = G
        J[outer,0,1] = J[outer,1,0] = -G*v*sign
    inner = ~outer
    if not inner.any():
        return pos,J,H

    y = w[inner]
    x = y/l
    e = ((l-abs(y))/l)*(1.+abs(x))
    c = shift/delta
    d = c*(c+.75)
    D = 1.+e*(c+d*e)
    r = 1./D
    de = c+2.*d*e
    dc = e*(1.+(2.*c+.75)*e)
    # u = z / delta. Differentiate first in (c,x). Group the terms
    # of u_xx and u_cc which cancel at the shoulders before evaluation.
    u = x*(.5+.5*r)
    ux = .5+.5*r+x*x*de*r*r
    uc = -.5*x*dc*r*r
    uxx = 3.*x*e*(c+c*c+2.*d+3.*c*d*e+2.*d*d*e*e+
                   4.*x*x*d*(c+d*e))*r**3
    ucc = x*e**3*(3.*c+1.5+(3.*d+.5625)*e)*r**3
    uxc = (-.5*dc+x*x*(1.+(4.*c+1.5)*e-2.*de*dc*r))*r*r
    dz = v*(1.+c)*uc
    zt = dz-v*u
    zw = (delta/l)*ux
    ztt = v*v*(1.+c)**2*ucc/delta
    ztw = (v/l)*((1.+c)*uxc-ux)
    zww = (delta/l)*uxx/l

    # P=(3+6u^2-u^4)/8. Evaluate both P-1 and P-uP' in factored form.
    f = (1.-abs(u))*(1.+abs(u))
    pm = -.125*f*(4.+f)
    p1 = u*(1.+.5*f)
    p2 = 1.5*f
    pos[inner,0] = G*(tau-v*((l-W)+delta*pm))
    pos[inner,1] = G*delta*u
    J[inner,0,0] = G*(inv_g2+.375*v*v*f*f-v*p1*zt)
    J[inner,0,1] = -G*v*p1*zw
    J[inner,1,0] = G*zt
    J[inner,1,1] = G*zw
    for a,b,zab,da,db in ((0,0,ztt,dz,dz),(0,1,ztw,dz,zw),(1,1,zww,zw,zw)):
        H[inner,0,a,b] = -G*v*(p1*zab+p2*da*db/delta)
        H[inner,1,a,b] = G*zab
    H[inner,:,1,0] = H[inner,:,0,1]
    return pos,J,H
