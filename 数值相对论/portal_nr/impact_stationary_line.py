"""Integrate a trilinear donor stencil over its connected angular segment."""
import math
import numpy as np
from numba import njit


@njit(inline='always')
def _cell(x,d,n):
    i=int(math.floor(x))
    if i==x and (d<0. or (d==0. and i==n-1)):i-=1
    return i


@njit(inline='always')
def _next(x,d,i):
    if d==0.:return math.inf
    return (i+(d>0.)-x)/d


@njit(inline='always')
def _needed(i,x,d):
    # A ray contained in a grid plane only needs nodes on that plane.
    return d!=0. or i==x or math.floor(x)!=x


@njit(inline='always')
def _live(active,i,j,k,x,d):
    n,m,l=active.shape
    if i<0 or i>=n-1 or j<0 or j>=m-1 or k<0 or k>=l-1:return False
    for a in (i,i+1):
        if not _needed(a,x[0],d[0]):continue
        for b in (j,j+1):
            if not _needed(b,x[1],d[1]):continue
            for c in (k,k+1):
                if _needed(c,x[2],d[2]) and not active[a,b,c]:return False
    return True


@njit(inline='always')
def _shape(x,d,i,t):
    # Within each interval the two weights are distances from its grid
    # planes. Subtract crossing times before scaling on near-grazing rays.
    if d==0.:return (i+1-x,x-i)
    a=(i-x)/d
    b=(i+1-x)/d
    left=(b-t)*d if math.isfinite(b) else (i+1-x)-d*t
    right=(t-a)*d if math.isfinite(a) else (x-i)+d*t
    return left,right


@njit(inline='always')
def _add(index,w,count,key,value):
    if value==0.:return count
    for l in range(count-1,-1,-1):
        if index[l]==key:
            w[l]+=value
            return count
    index[count]=key
    w[count]=value
    return count+1


@njit(cache=not __package__)
def _walk(x,d,active,stop,index,w,count,emit):
    n,m,l=active.shape
    i,j,k=_cell(x[0],d[0],n),_cell(x[1],d[1],m),_cell(x[2],d[2],l)
    sx,sy,sz=(1 if d[0]>0. else -1),(1 if d[1]>0. else -1),(1 if d[2]>0. else -1)
    lo=0.
    while lo<stop:
        if not _live(active,i,j,k,x,d):break
        tx,ty,tz=_next(x[0],d[0],i),_next(x[1],d[1],j),_next(x[2],d[2],k)
        hi=min(stop,tx,ty,tz)
        if hi>lo:
            if emit:
                # Each trilinear shape is cubic along the straight line.
                # A two-point Gauss rule is exact on this one voxel.
                a=(hi-lo)*(.5-.5/math.sqrt(3.))
                for t in (lo+a,hi-a):
                    u=_shape(x[0],d[0],i,t)
                    v=_shape(x[1],d[1],j,t)
                    z=_shape(x[2],d[2],k,t)
                    for r in range(8):
                        A,B,C=r//4,(r//2)%2,r%2
                        key=((i+A)*m+j+B)*l+k+C
                        value=(hi-lo)*u[A]*v[B]*z[C]
                        count=_add(index,w,count,key,value)
            else:count+=1
            lo=hi
        # Ties advance all crossed planes at once. Re-evaluate from the
        # original center to avoid drift of the later crossing times.
        if tx<=hi:i+=sx
        if ty<=hi:j+=sy
        if tz<=hi:k+=sz
    return lo,count


@njit(cache=not __package__)
def _rows(center,step,active):
    n=len(center)
    widths=np.empty(n)
    empty_i=np.empty(0,np.int64)
    empty_w=np.empty(0)
    size=1
    for i in range(n):
        x,d=center[i],step[i]
        right,a=_walk(x,d,active,.5,empty_i,empty_w,0,False)
        left,b=_walk(x,-d,active,right,empty_i,empty_w,0,False)
        widths[i]=min(left,right)
        size=max(size,a+b)
    idx=np.empty((n,8*size),np.int64)
    w=np.zeros(idx.shape)
    width=0
    for i in range(n):
        x,d=center[i],step[i]
        r=widths[i]
        if r==0.:
            # A boundary at the center leaves the point-interpolation
            # limit. Only a valid center has such a limit.
            _,k=_walk(x,np.zeros(3),active,.5,idx[i],w[i],0,True)
        else:
            _,k=_walk(x,d,active,r,idx[i],w[i],0,True)
            _,k=_walk(x,-d,active,r,idx[i],w[i],k,True)
        if not k:raise ValueError('no active trilinear support at the particle center')
        s=w[i,:k].sum()
        if not s>0.:raise ArithmeticError('invalid angular line integral')
        for j in range(k):
            if w[i,j]<0.:raise ArithmeticError('negative angular interpolation weight')
            w[i,j]/=s
        idx[i,k:]=idx[i,0]
        width=max(width,k)
    return idx[:,:width].copy(),w[:,:width].copy()


def integrate(center,step,active):
    """Return padded flattened donor indices and positive unit-sum rows.

    Coordinates are donor lattice indices. The full interval is
    center + t*step for -1/2 <= t <= 1/2. At a missing voxel either
    side ends at the nearer obstruction, preserving affine fields.
    """
    x=np.ascontiguousarray(center,dtype=float)
    d=np.ascontiguousarray(step,dtype=float)
    valid=np.ascontiguousarray(active,dtype=np.bool_)
    if x.ndim!=2 or x.shape[1]!=3 or d.shape!=x.shape:
        raise ValueError('need centers and full line vectors of shape (N,3)')
    if valid.ndim!=3 or min(valid.shape)<2:raise ValueError('need a 3-D donor lattice')
    if not np.isfinite(x).all() or not np.isfinite(d).all():
        raise ValueError('non-finite angular line')
    if np.any(x<0.) or np.any(x>np.array(valid.shape)-1):
        raise ValueError('particle center outside donor lattice')
    return _rows(x,d,valid)
