"""Matrix-free elliptic preconditioner for the four Einstein constraints.

The overlap transmits a scalar and the contravariant components of a vector.
Freeze the diagonal of the inverse spatial metric in the principal operator.
Mixed, connection, curvature, matter and *all* nonlinear terms are retained
in the outer defect evaluation. No physical field is smoothed here.
"""
import numpy as np
from numba import njit, prange


def _weights(x):
    a,b=np.diff(x)[:-1],np.diff(x)[1:]
    w=np.zeros((len(x),2))
    w[1:-1,0]=2/(a*(a+b))
    w[1:-1,1]=2/(b*(a+b))
    return w


@njit(parallel=True,cache=not __package__,nogil=True)
def _sweep(u,out,b,a,wx,wy,dz,pad,residual):
    _,nx,ny,nz=u.shape
    for row in prange((nx-2*pad)*(ny-2*pad)):
        i,j=pad+row//(ny-2*pad),pad+row%(ny-2*pad)
        for k in range(nz):
            xm,xp=wx[i,0]*a[0,i,j,k],wx[i,1]*a[0,i,j,k]
            ym,yp=wy[j,0]*a[1,i,j,k],wy[j,1]*a[1,i,j,k]
            z=a[2,i,j,k]/(dz*dz)
            d=xm+xp+ym+yp+2*z
            km,kp=(k-1 if k else nz-1),(k+1 if k+1<nz else 0)
            for m in range(4):
                v=u[m,i,j,k]
                r=(b[m,i,j,k]+xm*u[m,i-1,j,k]+xp*u[m,i+1,j,k]
                   +ym*u[m,i,j-1,k]+yp*u[m,i,j+1,k]
                   +z*(u[m,i,j,km]+u[m,i,j,kp])-d*v)
                out[m,i,j,k]=r if residual else v+.68*r/d


@njit(parallel=True,cache=not __package__,nogil=True)
def _blocks(u,out,b,a,sites,active,w,h):
    for n in prange(len(sites)):
        p=sites[n]
        if not active[p]:continue
        x,y,z=a[0,n],a[1,n],a[2,n]
        d=2*(x+y+z)
        for m in range(4):
            v=u[m,p]
            r=(b[m,n]*h*h+x*(u[m,p-w*w]+u[m,p+w*w])
               +y*(u[m,p-w]+u[m,p+w])+z*(u[m,p-1]+u[m,p+1])-d*v)
            out[m,p]=v+.68*r/d


def _restrict_axis(x,pad):
    # The two Dirichlet knots are included on all coarser levels.
    end=len(x)-pad
    take=np.arange(pad-1,end+1,2)
    if take[-1]!=end:take=np.append(take,end)
    w=np.zeros((len(take),3))
    for j in range(1,len(take)-1):
        l,p,r=take[j-1:j+2]
        w[j,1]=x[p+1]-x[p-1]
        if l<p-1:w[j,0]=x[p]-x[p-1]
        if r>p+1:w[j,2]=x[p+1]-x[p]
        w[j]/=w[j].sum()
    i=np.searchsorted(x[take],x).clip(1,len(take)-1)-1
    t=(x-x[take[i]])/(x[take[i+1]]-x[take[i]])
    return take,w,i,t


@njit(parallel=True,cache=not __package__,nogil=True)
def _restrict(r,a,b,d,ix,wx,iy,wy):
    _,nx,ny,nz=b.shape
    for row in prange((nx-2)*(ny-2)):
        i,j=1+row//(ny-2),1+row%(ny-2)
        for p in range(3):
            for q in range(3):
                w=wx[i,p]*wy[j,q]
                if w==0:continue
                ii,jj=ix[i]+p-1,iy[j]+q-1
                for m in range(4):
                    for k in range(nz):b[m,i,j,k]+=w*r[m,ii,jj,k]
                for m in range(3):
                    for k in range(nz):d[m,i,j,k]+=w*a[m,ii,jj,k]


@njit(parallel=True,cache=not __package__,nogil=True)
def _prolong(u,v,ix,tx,iy,ty,pad):
    _,nx,ny,nz=u.shape
    for row in prange((nx-2*pad)*(ny-2*pad)):
        i,j=pad+row//(ny-2*pad),pad+row%(ny-2*pad)
        l,r=ix[i],iy[j]
        x,y=tx[i],ty[j]
        for m in range(4):
            for k in range(nz):
                u[m,i,j,k]+=.8*((1-x)*((1-y)*v[m,l,r,k]+y*v[m,l,r+1,k])
                                 +x*((1-y)*v[m,l+1,r,k]+y*v[m,l+1,r+1,k]))


def _coarse(u,tmp,b,a,x,y,dz,pad,depth):
    """Semi-coarsen x,y only. The periodic ring is already much coarser."""
    ax,ay=_restrict_axis(x,pad),_restrict_axis(y,pad)
    ix,wx,iy,wy=*ax[:2],*ay[:2]
    shape=(len(ix),len(iy),u.shape[-1])
    c=np.zeros((4,*shape))
    d=np.zeros((3,*shape))
    _sweep(u,tmp,b,a,_weights(x),_weights(y),dz,pad,True)
    _restrict(tmp,a,c,d,ix,wx,iy,wy)
    v,t=np.zeros_like(c),np.zeros_like(c)
    X,Y=x[ix],y[iy]
    args=(c,d,_weights(X),_weights(Y),dz,1,False)
    if min(shape[:2])>=9 and depth<4:
        for _ in range(2):
            _sweep(v,t,*args)
            v,t=t,v
        _coarse(v,t,c,d,X,Y,dz,1,depth+1)
        n=3
    else:n=24
    for _ in range(n):
        _sweep(v,t,*args)
        v,t=t,v
    _prolong(u,v,*ax[2:],*ay[2:],pad)


def _vacuum_pad(q,pad):
    """Place the elliptic correction boundary in the static vacuum.

    Before atlas handoff, a global coarse solve with a fixed wall at the
    last usable cell seeds spurious waves directly beside the guard. Bound
    the continuum support using distance from the initial matter. The
    nonlinear residual is always evaluated out to the guard.
    """
    if 'atlas' in q.info or 'times' not in q.info:return pad
    if __package__:from . import far_chart
    else:import far_chart
    tau=q.info['times'][-1]
    nx,ny=q.shape[:2]
    x=far_chart.distance(q.x,0.,q.D)
    y=far_chart.distance(0.,q.y,q.D)
    i,j=np.flatnonzero(x<=tau)[[0,-1]]
    k,l=np.flatnonzero(y<=tau)[[0,-1]]
    return max(pad,min(i,nx-1-j,k,ny-1-l))


def solve(atlas,q,rhs,diag,*,cycles=1):
    """One coupled approximate inverse. Arrays ordered collar, base, fine."""
    b=rhs[0].reshape(4,*q.shape)
    a=diag[0].reshape(3,*q.shape)
    pad=_vacuum_pad(q,1 if atlas.levels else 5)
    u,tmp=np.zeros_like(b),np.zeros_like(b)
    exterior,buf=atlas.empty(),atlas.empty()
    wx,wy=_weights(q.x),_weights(q.y)
    for _ in range(cycles):
        for n in range(6):
            if n==3 and min(q.shape[:2])-2*pad>=7:
                _coarse(u,tmp,b,a,q.x,q.y,q.dz,pad,1)
                atlas.exchange(u,exterior)
            _sweep(u,tmp,b,a,wx,wy,q.dz,pad,False)
            for i,l in enumerate(atlas.levels):
                _blocks(exterior[i],buf[i],rhs[i+1],diag[i+1],
                        atlas.sites[i],atlas.active[i],l.w,l.h)
            u,tmp=tmp,u
            exterior,buf=buf,exterior
            atlas.exchange(u,exterior)
    return (u.reshape(4,-1),*exterior)
