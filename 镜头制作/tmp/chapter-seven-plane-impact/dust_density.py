"""Eulerian area density of the stationary and scattered streams, in units of rho0."""
import numpy as np
from numba import njit,prange


def impact_tables(model,t):
    q=np.linspace(-model.R,model.L,8193)
    dt=t-np.interp(q,model.Y,model.T)
    v=model.velocity(q)
    def flux(q):
        h=np.clip(-q/model.R,0,1)
        b=model.R*np.sqrt(1-h*h)
        return 2*(b-b**3/(3*model.R**2))
    dv=-(1+model.e)*model.rho/model.mass*v*(flux(q)-flux(q-model.L))
    # D is normal travel divided by cos(theta). B = -(1 + dD/dq).
    return (1+model.e)*v*dt, model.e-(1+model.e)*dv*dt


@njit(cache=True)
def interpolate(tab,u):
    i=max(0,min(len(tab)-2,int(u)))
    return tab[i]+(u-i)*(tab[i+1]-tab[i])


@njit(cache=True)
def residual(q,b2,y,radius,tab,invstep):
    s=y-q
    r2=b2+s*s
    return r2-radius*np.sqrt(r2)-interpolate(tab,(q+radius)*invstep)*s


@njit(cache=True,parallel=True)
def relative_density(xs,ys,cx,Y,R,L,D,B):
    field=np.zeros((len(ys),len(xs)),np.float32)
    invstep=(len(D)-1)/(L+R)
    for j in prange(len(ys)):
        y=ys[j]
        last=min(Y,y,L)
        for i in range(len(xs)):
            x=xs[i];b=x-cx;b2=b*b
            if abs(x)<=L/2 and 0<=y<=L and (b2>=R*R or y>Y+np.sqrt(R*R-b2)):
                field[j,i]=1.
            if last<=-R or y<=-R:continue
            lower=-R;upper=last
            if residual(lower,b2,y,R,D,invstep)>0 or residual(upper,b2,y,R,D,invstep)<0:continue
            # For an outgoing ray r^2-R*r = D(q)*(y-q). At any physical
            # crossing, the residual slope is (y-q)*B + D*sin(theta)^2 > 0.
            for k in range(19):
                mid=(lower+upper)/2
                if residual(mid,b2,y,R,D,invstep)>0:upper=mid
                else:lower=mid
            q=(lower+upper)/2;s=y-q;r=np.sqrt(b2+s*s)
            if r<R-4e-6 or s<=0.:continue
            c=s/r
            if not 0<=q+R*c<=L:continue
            u=(q+R)*invstep
            # |d(x0,y0)/d(theta,q)| = R*c; the denominator is the
            # absolute outgoing area Jacobian in the same coordinates.
            jac=r*c*interpolate(B,u)+interpolate(D,u)*b2/(r*r)
            field[j,i]+=R*c/jac
    return field
