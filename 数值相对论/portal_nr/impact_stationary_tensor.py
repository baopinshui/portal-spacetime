"""Binary64 small tensor products for the transported atlas."""
import numpy as np
from numba import njit,prange,types
from numba.extending import intrinsic


@intrinsic
def _fma(typingctx,x,y,z):
    # Keep the k ordering and explicit fused operations of FP64 GEMM.
    # Do not enable fastmath on the interpolation or residual sums.
    if (x,y,z)!=(types.float64,)*3:return None
    def emit(context,builder,signature,args):
        return builder.fma(*args)
    return types.float64(x,y,z),emit


@njit(cache=not __package__,parallel=True)
def gather_frames(src,i,B,j,out):
    """out[j] = B.T @ src[i] @ B for the distinct corner reader slots."""
    for p in prange(len(j)):
        t=np.empty((4,4))
        for m in range(4):
            for n in range(4):
                s=0.
                for k in range(4):s=_fma(B[p,k,m],src[i[p],k,n],s)
                t[m,n]=s
        for m in range(4):
            for n in range(4):
                s=0.
                for k in range(4):s=_fma(t[m,k],B[p,k,n],s)
                out[j[p],m,n]=s


@njit(inline='always')
def _time_column(a,J):
    return _fma(a[3],J[3,0],_fma(a[2],J[2,0],_fma(a[1],J[1,0],a[0]*J[0,0])))


@njit(inline='always')
def _flow(a,J,out):
    # The spatial label columns are the identity on the handoff slice.
    for j in range(4):out[0,j]=_time_column(a[:,j],J)
    out[0,0]=_time_column(out[0],J)
    for i in range(1,4):
        out[i,0]=_time_column(a[i],J)
        for j in range(1,4):out[i,j]=a[i,j]


@njit(cache=not __package__,parallel=True)
def material_frame(g,dg,J,H):
    """Transform the reference metric, retaining all mixed jet terms."""
    G=np.empty((len(g),4,4))
    d=np.empty((len(g),3,4,4))
    for p in prange(len(g)):
        _flow(g[p],J[p],G[p])
        first=_time_column(g[p,0],J[p])
        for k in range(3):
            _flow(dg[p,k+1],J[p],d[p,k])
            for j in range(4):
                # The inertial handoff also changes J[0,0].
                s=H[p,0,0,k+1]*(first if j==0 else g[p,0,j])
                for i in range(1,4):
                    # (g @ J)[i,j] equals G[i,j] on the spatial rows.
                    s=_fma(H[p,i,0,k+1],G[p,i,j],s)
                d[p,k,0,j]+=s
                d[p,k,j,0]+=s
    return G,d
