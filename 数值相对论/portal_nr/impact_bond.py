"""Localize the internal part of a discrete elastic stress along its bonds.

At quadrature node A the force on B is F_AB = volume_A dQ_A grad N_B.
Each directed bond contributes F_AB times (W_B - W_A) to dp/dt. For
r = x_B - x_A, this is minus the divergence of
F_AB (x) r integral_0^1 W(x_A+s r) ds. Subtract its nodal representation
F_AB (x) r W_A. The identity Q_A = sum_B r (x) grad N_B gives zero net
change in the volume-integrated spatial stress. Apply to both the live
configuration and the transported cold reference before subtracting.

The optional metric raises the force covector at the head. Its variation
along a bond is not included. No contact-polygon forces, parallel transport,
or additional density and energy flux are supplied by this module.
"""
import math
import numpy as np
from numba import njit,prange

if __package__:
    from .impact_mesh import _weights
    from . import impact_projection as compatible
else:
    from impact_mesh import _weights
    import impact_projection as compatible


_X,_W=np.polynomial.legendre.leggauss(4)


@njit
def _add(dst,x,y,z,tensor,scale,window=None,halo=0):
    i,j,k=int(math.floor(x+.5)),int(math.floor(y+.5)),int(math.floor(z+.5))
    # Evaluate the basis on the continuous lift. Only the storage address
    # is periodic. Keep in-halo writes in their original FP64 order.
    dz=z-k
    if halo and not 1<=k<dst.shape[2]-1:
        k=halo+(k-halo)%(dst.shape[2]-2*halo)
    if not (1<=i<dst.shape[0]-1 and 1<=j<dst.shape[1]-1 and 1<=k<dst.shape[2]-1):
        raise ArithmeticError('bond outside the common metric grid')
    first,last=0,3
    if window is not None:
        first=max(0,window[0]-k+1)
        last=min(3,window[1]-k+1)
        if first>=last:return
    wx=_weights(x-i)[0]
    wy=_weights(y-j)[0]
    wz=_weights(dz)[0]
    for a in range(3):
        for b in range(3):
            for c in range(first,last):
                w=scale*wx[a]*wy[b]*wz[c]
                for p in range(3):
                    for q in range(3):
                        dst[i+a-1,j+b-1,k+c-1,p,q]+=w*tensor[p,q]


@njit
def _path(dst,x,y,F,scale,origin,h):
    """Four-point Gauss on each polynomial segment of a quadratic spline."""
    _line(dst,x,y,F,scale,origin,h,0)


@njit
def _line(dst,x,y,F,scale,origin,h,halo):
    if F[0]==0. and F[1]==0. and F[2]==0.:
        return
    head=np.empty(3)
    step=np.empty(3)
    knot=np.empty(3)
    spacing=np.empty(3)
    tensor=np.empty((3,3))
    _integrate(dst,x,y,F,scale,origin,h,head,step,knot,spacing,tensor,None,halo)


@njit
def _integrate(dst,x,y,F,scale,origin,h,head,step,knot,spacing,tensor,window,halo=0):
    """Shared path quadrature, optionally writing just one azimuthal slab."""
    crossings=0
    for p in range(3):
        r=y[p]-x[p]
        for j in range(3):
            tensor[j,p]=scale*F[j]*r
        head[p]=(x[p]-origin[p])/h
        step[p]=r/h
        if r==0.:
            knot[p]=spacing[p]=2.
        else:
            i=math.floor(head[p]+.5)
            knot[p]=(i+(.5 if r>0. else -.5)-head[p])/step[p]
            spacing[p]=1./abs(step[p])
            crossings+=abs(math.floor(head[p]+step[p]+.5)-i)
    X,Y,Z=head
    dx,dy,dz=step
    _add(dst,X,Y,Z,tensor,-1.,window,halo)
    start=0.
    # All breakpoints come from crossing a half-integer in one of the
    # three axes. The product has degree at most six between breakpoints.
    for n in range(crossings+1):
        axis=0
        if knot[1]<knot[axis]:axis=1
        if knot[2]<knot[axis]:axis=2
        end=1. if n==crossings else min(1.,knot[axis])
        if end>start:
            mid=.5*(start+end)
            radius=.5*(end-start)
            for j in range(4):
                s=mid+radius*_X[j]
                _add(dst,X+s*dx,Y+s*dy,Z+s*dz,tensor,radius*_W[j],window,halo)
        start=end
        knot[axis]+=spacing[axis]


@njit
def _same(a,b):
    return a[0]==b[0] and a[1]==b[1] and a[2]==b[2]


@njit
def _pair(integrate,dst,x,y,F,x0,y0,F0,w,origin,h):
    if _same(x,x0) and _same(y,y0):
        if not _same(F,F0):
            integrate(dst,x,y,F-F0,w,origin,h)
    else:
        integrate(dst,x,y,F,w,origin,h)
        integrate(dst,x0,y0,F0,-w,origin,h)


@njit
def _bonds(dst,x,face,flux,x0,face0,base,Dp,Dr,Dn,layers,depth,origin,h,integrate,start,end):
    M,N,K=len(Dp),len(Dr),layers
    for n in range(start,end):
        i,j,k=n//(N*K)%M,n//K%N,n%K
        for offset in (-1,1):
            if 0<=i+offset<M:
                m=n+offset*N*K
                _pair(integrate,dst,x[n],x[m],flux[n,0],x0[n],x0[m],base[n,0],
                      Dp[i,i+offset],origin,h)
            if 0<=j+offset<N:
                m=n+offset*K
                _pair(integrate,dst,x[n],x[m],flux[n,1],x0[n],x0[m],base[n,1],
                      Dr[j,j+offset],origin,h)
        for l in range(max(0,k-2),min(K,k+3)):
            if l!=k and Dn[k,l]!=0.:
                m=n+l-k
                _pair(integrate,dst,x[n],x[m],flux[n,2],x0[n],x0[m],base[n,2],Dn[k,l]/depth[k],origin,h)
        if k==0:
            _pair(integrate,dst,x[n],face[n//K],flux[n,2],x0[n],face0[n//K],base[n,2],-1./depth[k],origin,h)


@njit
def _double(dst,x,flux,x0,base,n,m,axis,w,back,origin,h):
    if w==0. and back==0.:return
    a,b=flux[n,axis],flux[m,axis]
    c,d=base[n,axis],base[m,axis]
    if _same(x[n],x0[n]) and _same(x[m],x0[m]):
        if not (_same(a,c) and _same(b,d)):
            compatible.duplex(dst,x[n],x[m],a-c,w,b-d,back,origin,h,True)
    else:
        compatible.duplex(dst,x[n],x[m],a,w,b,back,origin,h,True)
        compatible.duplex(dst,x0[n],x0[m],c,-w,d,-back,origin,h,True)


@njit
def _edges(dst,x,face,flux,x0,face0,base,Dp,Dr,Dn,K,depth,origin,h,start,end):
    M,N=len(Dp),len(Dr)
    for n in range(start,end):
        i,j,k=n//(N*K)%M,n//K%N,n%K
        if i+1<M:
            _double(dst,x,flux,x0,base,n,n+N*K,0,Dp[i,i+1],Dp[i+1,i],origin,h)
        if j+1<N:
            _double(dst,x,flux,x0,base,n,n+K,1,Dr[j,j+1],Dr[j+1,j],origin,h)
        for l in range(k+1,min(K,k+3)):
            _double(dst,x,flux,x0,base,n,n+l-k,2,Dn[k,l]/depth[k],Dn[l,k]/depth[l],origin,h)
        if k==0:
            _pair(compatible.compact_path,dst,x[n],face[n//K],flux[n,2],x0[n],face0[n//K],
                  base[n,2],-1./depth[k],origin,h)


@njit(parallel=True)
def _parallel(buf,x,face,flux,x0,face0,base,Dp,Dr,Dn,layers,depth,origin,h):
    # Deterministic partitions so changed worker counts preserve restarts.
    for b in prange(len(buf)):
        start=len(x)*b//len(buf)
        end=len(x)*(b+1)//len(buf)
        _edges(buf[b],x,face,flux,x0,face0,base,Dp,Dr,Dn,layers,depth,origin,h,start,end)


def correction(collision,t,D,face,a,xyz,*,metric=None,stats=None,raw_add=None):
    """Return an additive correction to density(), with only ij components.

    metric is the current covariant metric at the material quadrature
    nodes. With no metric supplied the raising map is frozen to the cold
    spatial metric. Passing an empty dict as stats records the discarded
    antisymmetric part and the global integral of the correction. raw_add
    may supply unsymmetrized surface stress, shape (nx,ny,nz,3,3), in
    the same force-first, bond-direction-second order. Add it before
    symmetrizing so cancellation of local torque is visible in stats.
    """
    c=collision
    m=c.material
    h=c.mesh.dx
    if D.shape!=xyz.shape or xyz.shape!=m.p0.shape or face.shape!=m.mesh.surface+(3,):
        raise ValueError('inconsistent material or face coordinates')
    scale=m.vol[...,None,None]/(c.pair.h**2*h**3)
    inv0=np.linalg.inv(m.g0[...,1:,1:])
    inv=inv0 if metric is None else np.linalg.inv(metric[...,1:,1:])
    def flux(gi,dQ):
        # The last two indices here are derivative direction and force.
        q=(m.hat@dQ.swapaxes(-2,-1))@gi
        return np.ascontiguousarray(q*scale).reshape(-1,3,3)
    def points(x):
        return np.ascontiguousarray(x).reshape(-1,3)
    x0=np.broadcast_to(m.x+t*m.v0,xyz.shape)
    f0=np.broadcast_to(m.xface+t*m.v0[...,0,:],face.shape)
    args=(points(xyz),points(f0+face),flux(inv,a.dQ),points(x0),points(f0),
          flux(inv0,m.ref.dQ),m.Dp,m.Dr,m.Dn,c.mesh.layers,m.widths,c.origin,h)
    if getattr(c,'config',{}).get('commuting'):
        # Unit stride along axial grid lines, with separate buffers for
        # each of the eight deterministic partitions.
        buf=np.zeros((8,3,3)+c.xyz.shape[:3]).transpose(0,3,4,5,1,2)
        _parallel(buf,*args)
        raw=compatible.finish_bonds(buf)
    else:
        raw=np.zeros(c.xyz.shape[:3]+(3,3))
        _bonds(raw,*args,_path,0,len(args[0]))
    if raw_add is not None:
        if raw_add.shape!=raw.shape or not np.isfinite(raw_add).all():
            raise ValueError('inconsistent surface stress field')
        raw+=raw_add
    symmetric=.5*(raw+raw.swapaxes(-2,-1))
    if stats is not None:
        skew=.5*(raw-raw.swapaxes(-2,-1))
        norm=float(np.sqrt(np.sum(symmetric**2)))
        stats.update(peak=float(abs(symmetric).max()),skew_peak=float(abs(skew).max()),
                     skew_relative=float(np.sqrt(np.sum(skew**2)))/norm if norm else None,
                     integral_peak=float(abs(symmetric.sum(axis=(0,1,2))).max()*h**3))
    out=np.zeros_like(c.state[0])
    out[...,1:,1:]=symmetric
    return out
