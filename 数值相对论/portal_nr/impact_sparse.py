"""Four-node incidence operators for the frictionless normal contact problem.

The dual Hessian is B B^T. Forming it on the whole intersection graph
costs quadratic storage, even though each row of B has just four entries.
Only binding rows enter the factorization. Newton subiterations may reuse
their indices after solving and checking all inequalities anew.
"""
import numpy as np
from numba import njit


@njit(cache=not __package__)
def _active(ids,W,free,scales,vertices,capacity):
    """Dual active set, triangular factor on independent constraints only."""
    n=len(ids)
    R=np.zeros((capacity,capacity))
    idx=np.empty(capacity,np.int64)
    a=np.empty(capacity)
    h=np.empty(capacity)
    f=np.zeros(n)
    active=np.zeros(n,np.bool_)
    z=np.zeros(vertices)
    k=0
    j=-1
    for _ in range(10*n+5):
        if j<0:
            low=-1.e-14
            for i in range(n):
                if active[i]:continue
                gap=free[i]
                for r in range(4):gap+=scales[i]*W[i,r]*z[ids[i,r]]
                if gap<low:
                    low=gap
                    j=i
            if j<0:return f,z
        if k==capacity:return f,np.empty(0)
        gj=free[j]/scales[j]
        den=0.
        for r in range(4):
            gj+=W[j,r]*z[ids[j,r]]
            den+=W[j,r]**2
        for i in range(k):
            t=idx[i]
            v=0.
            for r in range(4):
                for s in range(4):
                    if ids[t,r]==ids[j,s]:v+=W[t,r]*W[j,s]
            for l in range(i):v-=R[l,i]*a[l]
            a[i]=v/R[i,i]
            den-=a[i]*a[i]
        alpha=-gj/den if den>8.e-15 else np.inf
        drop=-1
        for i in range(k-1,-1,-1):
            v=a[i]
            for l in range(i+1,k):v-=R[i,l]*h[l]
            h[i]=v/R[i,i]
            if h[i]>0. and f[idx[i]]<alpha*h[i]:
                alpha=f[idx[i]]/h[i]
                drop=i
        if not np.isfinite(alpha):raise ArithmeticError('dependent contact inequalities')
        f[j]+=alpha
        for i in range(k):f[idx[i]]-=alpha*h[i]
        if drop<0:
            active[j]=True
            idx[k]=j
            for i in range(k):R[i,k]=a[i]
            R[k,k]=np.sqrt(den)
            k+=1
            j=-1
        else:
            f[idx[drop]]=0.
            active[idx[drop]]=False
            for i in range(drop,k-1):
                idx[i]=idx[i+1]
                for l in range(i+2):R[l,i]=R[l,i+1]
            k-=1
            for i in range(drop,k):
                scale=np.hypot(R[i,i],R[i+1,i])
                co,si=R[i,i]/scale,R[i+1,i]/scale
                for l in range(i,k):
                    u,v=R[i,l],R[i+1,l]
                    R[i,l]=co*u+si*v
                    R[i+1,l]=co*v-si*u
        # Rebuild from the active list. Avoid drift in feasibility tests.
        z[:]=0.
        for i in range(k):
            t=idx[i]
            for r in range(4):z[ids[t,r]]+=W[t,r]*f[t]
        if j>=0:
            for r in range(4):z[ids[j,r]]+=W[j,r]*f[j]
    raise ArithmeticError('normal contact active set did not converge')


def equality(ids,weights,b,vertices):
    """Compute B.T (B B.T)^-1 b and its multipliers on a fixed support."""
    n=len(ids)
    if n<256:
        unique,inv=np.unique(ids,return_inverse=True)
        B=np.zeros((n,len(unique)))
        B[np.arange(n)[:,None],inv.reshape(n,4)]=weights
        lam=np.linalg.solve(B@B.T,b)
        z=np.zeros(vertices)
        z[unique]=B.T@lam
    else:
        from scipy.sparse import csr_matrix
        from scipy.sparse.linalg import splu
        B=csr_matrix((weights.ravel(),ids.ravel(),np.arange(n+1)*4),shape=(n,vertices))
        B.eliminate_zeros()
        lam=splu((B@B.T).tocsc(),permc_spec='MMD_AT_PLUS_A').solve(b)
        z=B.T@lam
    return z,lam


def _large(ids,W,free,scales,vertices):
    """Sparse pivoting above the small active-factor limit.

    No full Gram, including for nearly coincident intersection polygons.
    Simultaneously add independent violated rows when the basis is empty.
    """
    n=len(ids)
    f=np.zeros(n)
    basis=np.zeros(n,bool)
    taken=np.zeros(vertices,bool)
    for i in np.argsort(free,kind='stable'):
        if free[i]>=-1.e-14:break
        if not taken[ids[i]].any():
            taken[ids[i]]=True
            basis[i]=True
            f[i]=-free[i]/scales[i]
    z=np.bincount(ids.ravel(),weights=(f[:,None]*W).ravel(),minlength=vertices)
    j=None
    for _ in range(10*n+5):
        y=free/scales+np.einsum('ij,ij->i',W,z[ids])
        if j is None:
            g=y*scales
            g[basis]=0.
            j=int(g.argmin())
            if g[j]>=-1.e-14:return f,z
        rows=np.flatnonzero(basis)
        a=np.zeros(vertices)
        a[ids[j]]=W[j]
        v,h=equality(ids[rows],W[rows],np.einsum('ij,ij->i',W[rows],a[ids[rows]]),vertices)
        a-=v
        den=a@a
        alpha=-y[j]/den if den>8.e-15 else np.inf
        limit=np.divide(f[rows],h,out=np.full(len(h),np.inf),where=h>0.)
        drop=None
        if len(rows) and limit.min()<alpha:
            drop=rows[limit.argmin()]
            alpha=limit.min()
        if not np.isfinite(alpha):raise ArithmeticError('inconsistent contact pressure')
        f[j]+=alpha
        f[rows]-=alpha*h
        z+=alpha*a
        if drop is None:
            basis[j]=True
            j=None
        else:
            f[drop]=0.
            basis[drop]=False
    raise ArithmeticError('large contact active set did not converge')


def project(d,compliance,ids,weights,gap,hint=None):
    """Update the stationary component only, checking every geometric row."""
    free=gap+np.einsum('ij,ij->i',weights,d[ids])
    scale=np.sqrt(compliance)
    lam=np.zeros(len(ids))
    if free.min(initial=0.)>=-1.e-14:return lam,float(-free.min(initial=0.))
    def accurate(z):
        residual=free+np.einsum('ij,ij->i',weights,(z*scale)[ids])
        err=max(-residual.min(initial=0.),abs(residual[lam>0.]).max(initial=0.))
        if np.all(lam>=0.) and err<=2.e-14:
            d[:]+=z*scale
            return float(err)
        return None
    if hint is not None and hint.any():
        rows=ids[hint]
        B=weights[hint]*scale[rows]
        s=np.linalg.norm(B,axis=1)
        try:
            z,l=equality(rows,B/s[:,None],-free[hint]/s,len(d))
        except (np.linalg.LinAlgError,RuntimeError):
            pass
        else:
            lam[hint]=l/s
            err=accurate(z)
            if err is not None:return lam,err
            lam.fill(0.)
    mask=free<0.
    while True:
        rows=ids[mask]
        B=weights[mask]*scale[rows]
        s=np.linalg.norm(B,axis=1)
        W=B/s[:,None]
        if len(s)>5000:
            f,z=_large(rows,W,free[mask],s,len(d))
        else:
            f,z=_active(rows,W,free[mask],s,len(d),min(len(s),768))
            if not len(z):f,z=_large(rows,W,free[mask],s,len(d))
        lam[mask]=f/s
        err=accurate(z)
        if err is not None:return lam,err
        add=(~mask)&(free+np.einsum('ij,ij->i',weights,(z*scale)[ids]) < -2.e-14)
        if not add.any():raise ArithmeticError('contact residual or multiplier failed')
        mask|=add
