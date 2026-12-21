"""Componentwise test functions for collocated symmetric stress.

Let K=B2 and A be averaging over [-h,h]. A test of tensor component
(mu,nu) has A^(2-n) K on an axis occurring n times among mu,nu.
Thus d(AK)/dx = D0 K and d(A^2 K)/dx = D0 AK exactly. Differentiating
a moving marker commutes with the centered momentum divergence. All three
shapes are nonnegative partitions of unity with the same first moment.

The variational metric pullback uses the exact transpose. No operation is
applied to the evolved metric or to the analytic incident solution.
"""
import math
import numpy as np
from numba import njit,prange

@njit
def weights(u):
    # u in [-1/2,1/2], offsets -3..3. The centered cardinal recurrence
    # gives B3 at half-integers and B4 at integers without cancellation.
    z=u+.5
    w=np.zeros((3,7))
    w[0,2],w[0,3],w[0,4]=.5*(1.-z)**2,.75-u*u,.5*z*z
    p=np.zeros(4)
    for j in range(3):
        a=w[0,j+2]/3.
        p[j]+=(1.+j-z)*a
        p[j+1]+=(2.+z-j)*a
    for j in range(4):
        w[1,j+1]+=.5*p[j]
        w[1,j+2]+=.5*p[j]
        a=(1.+j-z)*p[j]/16.
        b=(3.+z-j)*p[j]/16.
        w[2,j]+=a
        w[2,j+1]+=2.*a+b
        w[2,j+2]+=a+2.*b
        w[2,j+3]+=b
    return w

@njit
def derivatives(w,u):
    dw=np.zeros_like(w)
    dw[0,2],dw[0,3],dw[0,4]=u-.5,-2.*u,u+.5
    for k in range(1,3):
        for j in range(1,6):
            dw[k,j+1]+=.5*w[k-1,j]
            dw[k,j-1]-=.5*w[k-1,j]
    return dw

@njit
def locate(x,y,z,shape):
    i,j,k=int(math.floor(x+.5)),int(math.floor(y+.5)),int(math.floor(z+.5))
    if not (3<=i<shape[0]-3 and 3<=j<shape[1]-3 and 3<=k<shape[2]-3):
        raise ArithmeticError('seven-point stress donor missing')
    return i,j,k

@njit
def _indices(points,h,origin,shape):
    ijk=np.empty((len(points),3),np.int64)
    uvw=np.empty((len(points),3))
    for t in range(len(points)):
        x=(points[t,0]-origin[0])/h
        y=(points[t,1]-origin[1])/h
        z=(points[t,2]-origin[2])/h
        i,j,k=locate(x,y,z,shape)
        ijk[t,0],ijk[t,1],ijk[t,2]=i,j,k
        uvw[t,0],uvw[t,1],uvw[t,2]=x-i,y-j,z-k
    return ijk,uvw

@njit
def _sparse(dst,idx,F,stress):
    for t in range(len(idx)):
        i,j,k=idx[t]
        a,b,c=weights(F[t,0]),weights(F[t,1]),weights(F[t,2])
        for m in range(4):
            for n in range(4):
                s=stress[t,m,n]
                if s==0.:continue
                u,v,w=2-(m==1)-(n==1),2-(m==2)-(n==2),2-(m==3)-(n==3)
                for r in range(2-u,5+u):
                    for q in range(2-v,5+v):
                        f=s*a[u,r]*b[v,q]
                        for l in range(2-w,5+w):
                            dst[i+r-3,j+q-3,k+l-3,m,n]+=f*c[w,l]

@njit(parallel=True)
def _scatter_chunk(storage,idx,F,stress):
    count=len(idx)
    W=np.empty((count,3,3,7))
    for t in prange(count):
        for o in range(3):
            W[t,o]=weights(F[t,o])
    for z0 in prange(16):
        m,n=np.int64(z0)//4,np.int64(z0)%4
        u,v,w=2-(m==1)-(n==1),2-(m==2)-(n==2),2-(m==3)-(n==3)
        acc=storage[m,n]
        for t in range(count):
            s=stress[t,m,n]
            if s==0.:continue
            i,j,k=idx[t]
            for r in range(2-u,5+u):
                for q in range(2-v,5+v):
                    f=s*W[t,0,u,r]*W[t,1,v,q]
                    I=i+r-3
                    J=j+q-3
                    if w==2:
                        acc[I,J,k-3]+=f*W[t,2,w,0]
                        acc[I,J,k+3]+=f*W[t,2,w,6]
                    if w!=0:
                        acc[I,J,k-2]+=f*W[t,2,w,1]
                        acc[I,J,k+2]+=f*W[t,2,w,5]
                    acc[I,J,k-1]+=f*W[t,2,w,2]
                    acc[I,J,k]+=f*W[t,2,w,3]
                    acc[I,J,k+1]+=f*W[t,2,w,4]


@njit
def scatter(dst,points,h,origin,stress):
    """Component-owned deposition. Every tile preserves original marker order.

    The 63 kernel coefficients are transient, even for million-point
    volumes. Pack the destination once, never once per marker block.
    """
    count=len(points)
    if count<64 or 147*count<dst.shape[0]*dst.shape[1]*dst.shape[2]:
        idx,F=_indices(points,h,origin,dst.shape)
        return _sparse(dst,idx,F,stress)
    storage=np.ascontiguousarray(dst.transpose(3,4,0,1,2))
    for start in range(0,count,16384):
        end=min(start+16384,count)
        idx,F=_indices(points[start:end],h,origin,dst.shape)
        _scatter_chunk(storage,idx,F,stress[start:end])
    dst[:]=storage.transpose(2,3,4,0,1)


@njit(parallel=True)
def gather(grid,points,h,origin,value_only=False):
    """Independent markers, with the original z contraction order."""
    idx,F=_indices(points,h,origin,grid.shape)
    out=np.empty((len(points),4,4))
    du=np.empty((0 if value_only else len(points),3,4,4))
    for t in prange(len(points)):
        i,j,k=idx[t]
        x,y,z=F[t]
        a,b,c=weights(x),weights(y),weights(z)
        if not value_only:
            A,B,C=derivatives(a,x),derivatives(b,y),derivatives(c,z)
        for m in range(4):
            for n in range(m,4):
                u,v,w=2-(m==1)-(n==1),2-(m==2)-(n==2),2-(m==3)-(n==3)
                s,dx,dy,dz=0.,0.,0.,0.
                for r in range(2-u,5+u):
                    for q in range(2-v,5+v):
                        f,g=0.,0.
                        I=i+r-3
                        J=j+q-3
                        if w==2:
                            y0=grid[I,J,k-3,m,n]
                            f+=y0*c[w,0]
                            if not value_only:g+=y0*C[w,0]
                        if w!=0:
                            y0=grid[I,J,k-2,m,n]
                            f+=y0*c[w,1]
                            if not value_only:g+=y0*C[w,1]
                        for l in range(2,5):
                            y0=grid[I,J,k+l-3,m,n]
                            f+=y0*c[w,l]
                            if not value_only:g+=y0*C[w,l]
                        if w!=0:
                            y0=grid[I,J,k+2,m,n]
                            f+=y0*c[w,5]
                            if not value_only:g+=y0*C[w,5]
                        if w==2:
                            y0=grid[I,J,k+3,m,n]
                            f+=y0*c[w,6]
                            if not value_only:g+=y0*C[w,6]
                        s+=a[u,r]*b[v,q]*f
                        if not value_only:
                            dx+=A[u,r]*b[v,q]*f
                            dy+=a[u,r]*B[v,q]*f
                            dz+=a[u,r]*b[v,q]*g
                out[t,m,n]=out[t,n,m]=s
                if not value_only:
                    du[t,0,m,n]=du[t,0,n,m]=dx/h
                    du[t,1,m,n]=du[t,1,n,m]=dy/h
                    du[t,2,m,n]=du[t,2,n,m]=dz/h
    return out,du


# S_ij = (F_i r_j + F_j r_i) (mean(W)-W_A)
#         - r_i r_j integral (1-s) F . grad_marker W ds
# is symmetric and has exactly the same divergence as the directed bond
# correction. The difference is a curl in the last index. See the
# pointwise discrete identity exercised by test_impact_projection.py.
_X,_W=np.polynomial.legendre.leggauss(6)

@njit
def _moment(dst,x,y,z,tensor,scale):
    i,j,k=locate(x,y,z,dst.shape)
    a,b,c=weights(x-i),weights(y-j),weights(z-k)
    A,B,C=derivatives(a,x-i),derivatives(b,y-j),derivatives(c,z-k)
    for m in range(3):
        for n in range(m,3):
            tx=scale*tensor[m,n,0]
            ty=scale*tensor[m,n,1]
            tz=scale*tensor[m,n,2]
            if tx==ty==tz==0.:continue
            u,v,w=2-(m==0)-(n==0),2-(m==1)-(n==1),2-(m==2)-(n==2)
            for r in range(2-u,5+u):
                for q in range(2-v,5+v):
                    f=tx*A[u,r]*b[v,q]+ty*a[u,r]*B[v,q]
                    g=tz*a[u,r]*b[v,q]
                    # Three fixed spline supports. Keep exactly the same
                    # accumulation order at each physical tensor entry.
                    Z=dst[i+r-3,j+q-3,:,m,n]
                    Z[k-1]+=f*c[w,2]+g*C[w,2]
                    Z[k]+=f*c[w,3]+g*C[w,3]
                    Z[k+1]+=f*c[w,4]+g*C[w,4]
                    if w:
                        Z[k-2]+=f*c[w,1]+g*C[w,1]
                        Z[k+2]+=f*c[w,5]+g*C[w,5]
                        if w==2:
                            Z[k-3]+=f*c[w,0]+g*C[w,0]
                            Z[k+3]+=f*c[w,6]+g*C[w,6]

@njit
def _compact_basis(u):
    """Unaveraged cardinal splines B2, B3, B4 and their derivatives.

    B3 is half a cell to the left of its stored index after evaluation
    of the final two-point average. B4 uses the symmetric three-point
    average. Keep both integer shifts out of the per-bond quadrature.
    """
    z=u+.5
    w=np.zeros((3,5))
    dw=np.zeros_like(w)
    w[0,0],w[0,1],w[0,2]=.5*(1.-z)**2,.75-u*u,.5*z*z
    dw[0,0],dw[0,1],dw[0,2]=u-.5,-2.*u,u+.5
    for k in range(1,3):
        for j in range(k+2):
            v=w[k-1,j]
            w[k,j]+=(1.+j-z)*v/(k+2.)
            w[k,j+1]+=(1.+k+z-j)*v/(k+2.)
            dw[k,j]-=v
            dw[k,j+1]+=v
    return w,dw


@njit
def _compact_moment(dst,x,y,z,tensor,scale):
    i,j,k=locate(x,y,z,dst.shape)
    a,A=_compact_basis(x-i)
    b,B=_compact_basis(y-j)
    c,C=_compact_basis(z-k)
    for m in range(3):
        for n in range(m,3):
            tx=scale*tensor[m,n,0]
            ty=scale*tensor[m,n,1]
            tz=scale*tensor[m,n,2]
            if tx==ty==tz==0.:continue
            u,v,w=2-(m==0)-(n==0),2-(m==1)-(n==1),2-(m==2)-(n==2)
            i0,j0,k0=i-1-(u>0),j-1-(v>0),k-1-(w>0)
            for r in range(3+u):
                for q in range(3+v):
                    f=tx*A[u,r]*b[v,q]+ty*a[u,r]*B[v,q]
                    g=tz*a[u,r]*b[v,q]
                    Z=dst[i0+r,j0+q,:,m,n]
                    Z[k0]+=f*c[w,0]+g*C[w,0]
                    Z[k0+1]+=f*c[w,1]+g*C[w,1]
                    Z[k0+2]+=f*c[w,2]+g*C[w,2]
                    if w:Z[k0+3]+=f*c[w,3]+g*C[w,3]
                    if w==2:Z[k0+4]+=f*c[w,4]+g*C[w,4]


def finish_bonds(buf):
    """Finish the exact tensor-product test functions once per grid.

    Compact contributions have a zero border of the required width
    from locate(). Shifts never wrap around a physical boundary.
    """
    raw=buf.sum(axis=0)
    for i in range(3):
        for j in range(i,3):
            a=raw[...,i,j]
            for axis in range(3):
                order=2-(i==axis)-(j==axis)
                if order==1:
                    a[:]=.5*(a+np.roll(a,1,axis))
                elif order==2:
                    a[:]=.25*((np.roll(a,-1,axis)+np.roll(a,1,axis))+2.*a)
            if j!=i:raw[...,j,i]=a
    return raw


@njit
def duplex(dst,x,y,F,scale,G,back,origin,h,compact=False):
    """Accumulate the upper triangle. (1-s) times a derivative of
    B2*B4*B4 or B3*B3*B4 is at most degree ten on each segment.
    """
    # Under s -> 1-s the two factors r and d reverse together.
    # Thus the return edge uses the same kernel and weight s instead
    # of 1-s. Both quadratures share every donor and derivative.
    if (scale==0. or F[0]==F[1]==F[2]==0.) and (back==0. or G[0]==G[1]==G[2]==0.):return
    r=y-x
    head=(x-origin)/h
    d=r/h
    knot=np.empty(3)
    step=np.empty(3)
    tensor=np.empty((3,3,3))
    fwd=np.empty_like(tensor)
    rev=np.empty_like(tensor)
    crossings=0
    for p in range(3):
        if d[p]==0.:
            knot[p]=step[p]=2.
        else:
            i=math.floor(head[p]+.5)
            knot[p]=(i+(.5 if d[p]>0. else -.5)-head[p])/d[p]
            step[p]=1./abs(d[p])
            crossings+=abs(math.floor(head[p]+d[p]+.5)-i)
        for j in range(3):
            for k in range(j,3):
                fwd[j,k,p]=scale*((F[j]*r[k]+F[k]*r[j])*d[p]-F[p]*r[j]*d[k])
                rev[j,k,p]=back*((G[j]*r[k]+G[k]*r[j])*d[p]-G[p]*r[j]*d[k])
    start=0.
    for n in range(crossings+1):
        a=0
        if knot[1]<knot[a]:a=1
        if knot[2]<knot[a]:a=2
        end=1. if n==crossings else min(1.,knot[a])
        if end>start:
            m=.5*(start+end)
            radius=.5*(end-start)
            for j in range(6):
                s=m+radius*_X[j]
                for mu in range(3):
                    for nu in range(mu,3):
                        for p in range(3):
                            tensor[mu,nu,p]=(1.-s)*fwd[mu,nu,p]+s*rev[mu,nu,p]
                X,Y,Z=head[0]+s*d[0],head[1]+s*d[1],head[2]+s*d[2]
                if compact:_compact_moment(dst,X,Y,Z,tensor,radius*_W[j])
                else:_moment(dst,X,Y,Z,tensor,radius*_W[j])
        knot[a]+=step[a]
        start=end

@njit
def path(dst,x,y,F,scale,origin,h):
    duplex(dst,x,y,F,scale,F,0.,origin,h)

@njit
def compact_path(dst,x,y,F,scale,origin,h):
    duplex(dst,x,y,F,scale,F,0.,origin,h,True)

def symmetric(a):
    return np.triu(a)+np.triu(a,1).swapaxes(-1,-2)
