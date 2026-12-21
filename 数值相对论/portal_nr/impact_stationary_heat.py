"""Ordered parallel deposition of the signed periodic heat flux."""
import math
import numpy as np
from numba import get_num_threads,njit,prange

if __package__:
    from . import impact_bond as bond
else:
    import impact_bond as bond


@njit(inline='always')
def _slabs(lo,hi,size,count,extent):
    """Inclusive interval of owners, taken modulo count, without duplicates.

    Only centres outside the three-plane halo are translated by a
    period. extent includes tile alignment padding, size does not.
    """
    period=size-6
    first,last=lo*count//extent,hi*count//extent
    if lo<0:
        if hi<0 or hi>=size:return 0,count-1
        first=max(last-count+1,(lo+period)*count//extent-count)
    elif hi>=size:
        if lo>=size:return 0,count-1
        last=min(first+count-1,count+(hi-period)*count//extent)
    return first,last


@njit(cache=not __package__)
def _bins(shape,x,y,origin,h,n):
    """Group bonds by the output slabs touched by their spline footprints.

    A linear path is monotone in each coordinate. The two endpoint
    spline centres plus one cell on either side enclose every sample.
    Only the two transverse axes have physical limits.
    """
    size=shape[2]
    spans=np.empty((len(x),2),np.int32)
    ptr=np.zeros(n+1,np.int64)
    for i in range(len(x)):
        for d in range(3):
            a=(x[i,d]-origin[d])/h
            b=a+(y[i,d]-x[i,d])/h
            lo,hi=math.floor(min(a,b)+.5)-1,math.floor(max(a,b)+.5)+1
            if d<2 and (lo<0 or hi>=shape[d]):return ptr,np.empty(0,np.int64)
        first,last=_slabs(lo,hi,size,n,size)
        spans[i,0],spans[i,1]=first,last
        for k in range(first,last+1):ptr[k%n+1]+=1
    for k in range(n):ptr[k+1]+=ptr[k]
    jobs=np.empty(ptr[-1],np.int64)
    cursor=ptr.copy()
    for i in range(len(x)):
        for slab in range(spans[i,0],spans[i,1]+1):
            k=slab%n
            jobs[cursor[k]]=i
            cursor[k]+=1
    return ptr,jobs


@njit(cache=not __package__,parallel=True)
def _deposit(raw,x,y,J,origin,h,scale,ptr,jobs):
    n=len(ptr)-1
    size=raw.shape[2]
    for k in prange(n):
        window=((k*size+n-1)//n,((k+1)*size+n-1)//n)
        F=np.empty(3)
        head=np.empty(3)
        step=np.empty(3)
        knot=np.empty(3)
        spacing=np.empty(3)
        tensor=np.empty((3,3))
        for m in range(ptr[k],ptr[k+1]):
            i=jobs[m]
            for d in range(3):F[d]=-scale*J[i,d]
            if F[0]==0. and F[1]==0. and F[2]==0.:continue
            bond._integrate(raw,x[i],y[i],F,1.,origin,h,head,step,knot,spacing,tensor,window,3)
            # The correction at the head must follow all Gauss samples.
            # Combining the two head terms changes accumulated roundoff.
            bond._add(raw,head[0],head[1],head[2],tensor,1.,window,3)


def deposit(raw,x,y,J,origin,h,scale):
    n=min(get_num_threads(),max(1,raw.shape[2]//8))
    ptr,jobs=_bins(raw.shape,x,y,origin,h,n)
    if not len(jobs):return False
    _deposit(raw,x,y,J,origin,h,scale,ptr,jobs)
    return True


@njit(cache=not __package__,parallel=True)
def symmetric(raw,out):
    """Construct the spatial stress without a second full 3×3 grid."""
    for i in prange(out.shape[0]):
        for j in range(out.shape[1]):
            for k in range(out.shape[2]):
                for p in range(4):
                    out[i,j,k,0,p]=out[i,j,k,p,0]=0.
                for p in range(3):
                    for q in range(p,3):
                        t=.5*(raw[i,j,k+3,p,q]+raw[i,j,k+3,q,p])
                        out[i,j,k,p+1,q+1]=out[i,j,k,q+1,p+1]=t
    return out
