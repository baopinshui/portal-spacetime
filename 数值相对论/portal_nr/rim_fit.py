"""Linearized Einstein transfer restricted to newly inserted rim nodes.

The three-point Hessian, tensor-product mixed derivatives and the connection
terms are differentiated on the actual receiving mesh. All crossing planes
participate in one least-squares fit. The stress tensor is frozen at its first
fixed-momentum evaluation. The solver re-evaluates it on the finished data.
"""
import numpy as np
from numba import njit, prange
from scipy.sparse import csc_matrix

if __package__:
    from . import projection_residual as pr
else:
    import projection_residual as pr

_CACHE = not __package__
_S, _A, _B, _M, _N = pr._S, pr._A, pr._B, pr._M, pr._N
# Centre, three axial pairs, then the twelve cross neighbours.
_OFF = np.array(sorted(((i, j, k) for i in range(-1,2) for j in range(-1,2)
                        for k in range(-1,2) if abs(i)+abs(j)+abs(k) <= 2),
                       key=lambda x: sum(map(abs,x))), dtype=np.int64)


@njit(cache=_CACHE)
def _jacobian(p, q, inv, T, site, pol, A, B, C):
    """Partials dR/dg[pol], dR/dp, dR/dq, where p and q are packed jets.

    Only the local inverse metric factors depend directly on g. q and p
    are independent here, including at nonuniform stencils with nonzero
    centre weights. The subtraction on the reference solution is constant.
    """
    lower = np.empty((10,4))
    upper = np.empty((10,4))
    pr._einstein(p, q, inv, lower, upper, np.empty(4), False)
    dinv = np.zeros((4,4))
    if pol.size:
        for i in range(4):
            for j in range(4):
                for l in range(4):
                    for k in range(4):
                        dinv[i,j] -= inv[i,l]*pol[_S[l,k]]*inv[k,j]
                A[i] -= dinv[0,j]*T[_S[j,i],site]
    for a in range(3,6):
        i,j = _M[a], _N[a]
        for b in range(6):
            m,n = _M[b], _N[b]
            mi,mj,ni,nj = _S[m,i], _S[m,j], _S[n,i], _S[n,j]
            r = .5*(q[ni,mj]+q[mj,ni]-q[nj,mi]-q[mi,nj])
            dr = 0.
            for l in range(4):
                r += lower[mj,l]*upper[ni,l]-lower[mi,l]*upper[nj,l]
                if pol.size:
                    for k in range(4):
                        dr += dinv[l,k]*(lower[mj,l]*lower[ni,k]-lower[mi,l]*lower[nj,k])
            for c,u,v,sign in ((0,i,j,-1.),(i,0,j,1.),(j,0,i,-1.)):
                h = sign*(inv[u,m]*inv[v,n]-inv[u,n]*inv[v,m])
                if pol.size:
                    dh = sign*(dinv[u,m]*inv[v,n]+inv[u,m]*dinv[v,n]
                               -dinv[u,n]*inv[v,m]-inv[u,n]*dinv[v,m])
                    A[c] += dh*r+h*dr
                C[c,ni,mj] += .5*h
                C[c,mj,ni] += .5*h
                C[c,nj,mi] -= .5*h
                C[c,mi,nj] -= .5*h
                # dΓ_lrs = (dp_r,ls + dp_s,lr - dp_l,rs)/2.
                for rs,partner,sgn in ((mj,ni,1.),(ni,mj,1.),(mi,nj,-1.),(nj,mi,-1.)):
                    x,y = _A[rs], _B[rs]
                    for l in range(4):
                        f = .5*h*sgn*upper[partner,l]
                        B[c,x,_S[l,y]] += f
                        B[c,y,_S[l,x]] += f
                        B[c,l,rs] -= f


@njit(cache=_CACHE)
def _difference(off,wx,wy,wz):
    d = np.zeros(4)
    dd = np.zeros(10)
    W = np.empty((3,3))
    count = 0
    for a in range(3):
        w = wx if a == 0 else wy if a == 1 else wz
        h = off[a]
        W[a,0] = 1. if h == 0 else 0.
        W[a,1] = w[0]-w[1] if h == 0 else -w[0] if h < 0 else w[1]
        W[a,2] = -w[2]-w[3] if h == 0 else w[2] if h < 0 else w[3]
        if h:count += 1
    for a in range(3):
        if count == (1 if off[a] else 0):
            d[1+a] = W[a,1]
            dd[_S[1+a,1+a]] = W[a,2]
        for b in range(a):
            dd[_S[1+a,1+b]] = W[a,1]*W[b,1]*W[3-a-b,0]
    return d,dd


@njit(cache=_CACHE, parallel=True)
def _assemble(frame,T,base,grad,xw,yw,wz,ny,nz,rows,source,pol,values,indices):
    """Build the 19 + 6*7 donor blocks per new node, in column order."""
    for rid in prange(rows.size):
        k = rows[rid]
        xy,z = k//nz,k%nz
        x,y = xy//ny,xy%ny
        wx,wy = xw[x],yw[y]
        p0,q0 = np.zeros((4,10)),np.zeros((10,10))
        for s in range(10):
            f = base[s]
            p0[1,s],p0[2,s] = grad[0,s,xy],grad[1,s,xy]
            q0[4,s] = pr._curvature(f,xy,-ny,ny,wx)
            q0[5,s] = pr._cross(f,xy,-ny,ny,wx,-1,1,wy)
            q0[7,s] = pr._curvature(f,xy,-1,1,wy)
        g,p,q = np.empty(10),np.empty((4,10)),np.empty((10,10))
        pr._jets(frame,k,ny*nz,nz,nz-1 if z==0 else -1,1-nz if z==nz-1 else 1,
                 wx,wy,wz,base,xy,p0,q0,g,p,q,True)
        inv = np.empty((4,4))
        pr._inverse(g,inv)  # The caller validated the slice with pr.collar.
        A,B,C = np.zeros(4),np.zeros((4,4,10)),np.zeros((4,10,10))
        local = source[k]
        _jacobian(p,q,inv,T,k,pol[local] if local>=0 else np.empty(0),A,B,C)
        for off in range(19):
            i,j,l = _OFF[off]
            col = source[((x+i)*ny+y+j)*nz+(z+l)%nz]
            if col<0:continue
            d,dd = _difference(_OFF[off],wx,wy,wz)
            indices[col,off] = rid
            for c in range(4):
                value = A[c] if off==0 else 0.
                for s in range(1,10):
                    coef = 0.
                    for a in range(1,4):coef += B[c,a,s]*d[a]
                    for a in range(4,10):coef += C[c,a,s]*dd[a]
                    value += coef*pol[col,s]
                # g00 does enter first spatial derivatives of the connections.
                for a in range(1,4):value += B[c,a,0]*d[a]*pol[col,0]
                values[col,off,c] = value
                if off<7:
                    for s in range(4,10):
                        v = B[c,0,s] if off==0 else 0.
                        for a in range(1,4):v += C[c,a,s]*d[a]
                        values[col,19+7*(s-4)+off,c] = v


def _masks(shape,active):
    """Support is the union of all donor stencil footprints, including z seams."""
    support = np.zeros(shape[:2],bool)
    i,j = np.nonzero(active)
    for di in (-1,0,1):
        for dj in (-1,0,1):
            support[i+di,j+dj] = True
    donors = np.broadcast_to(active[...,None],shape).ravel()
    source = np.full(donors.size,-1,np.int32)
    source[donors] = np.arange(donors.sum(),dtype=np.int32)
    rows = np.flatnonzero(np.broadcast_to(support[...,None],shape))
    return donors,source,rows


def _polarization(g):
    # Trace reversal is proportional to g_0 ⊗ g_0. Its spatial divergence
    # vanishes in the frozen harmonic symbol for *every* spatial direction.
    return (2*g[:,0,_A]*g[:,0,_B]-g[:,0,0,None]*g[:,_A,_B])


def _columns(U,T,f,active):
    x,y = map(np.asarray,f['axes_xy'])
    nz = U.shape[-1]
    bg,grad = pr.metric(x[:,None],y[None,:],f['D'])
    base = bg[_A,_B].reshape(10,-1)
    grad = np.ascontiguousarray(grad[:,_A,_B]).reshape(2,10,-1)
    donors,source,rows = _masks(U.shape[1:],active)
    g = (U[:10,active]+base[:,active.ravel(),None]).reshape(10,-1).T[:,_S]
    pol = np.ascontiguousarray(_polarization(g))
    n = len(pol)
    values = np.empty((n,61,4))
    indices = np.empty((n,19),np.int32)
    _assemble(U.reshape(20,-1),T.reshape(10,-1),base,grad,pr._axis(x,len(x)),
              pr._axis(y,len(y)),pr._weights(f['spacing'][3]),len(y),nz,rows,
              source,pol,values,indices)
    return values,indices,pol,rows,g,base


def _weights(U,base,rows,f):
    """Equal coefficient on coordinate and physical constraints.

    Integral of R_mu R_mu dx and (H² + γ^ij M_i M_j) sqrt(γ) dx,
    H=R_0-β^i R_i, M_i=α R_i. A single positive 4x4 factor per point.
    """
    x,y = map(np.asarray,f['axes_xy'])
    i,j,k = np.unravel_index(rows,U.shape[1:])
    g = (U[:10,i,j,k]+base[:,rows//U.shape[-1]]).T[:,_S]
    H = g[:,1:,1:]
    v = np.sqrt(np.linalg.det(H))
    inv = np.linalg.inv(H)
    b = np.einsum('nij,nj->ni',inv,g[:,0,1:])
    a2 = np.einsum('ni,ni->n',b,g[:,0,1:])-g[:,0,0]
    M = np.empty_like(g)
    M[:,0,0] = 1.
    M[:,0,1:] = M[:,1:,0] = -b
    M[:,1:,1:] = b[:,:,None]*b[:,None,:]+inv*a2[:,None,None]
    M *= v[:,None,None]
    M += np.eye(4)
    volume = np.gradient(x)[i]*np.gradient(y)[j]
    return np.ascontiguousarray(np.linalg.cholesky(M*volume[:,None,None]).transpose(0,2,1))


def _velocity(g):
    """Orthonormal symmetric spatial tensors as coordinate velocity corrections."""
    lower = np.linalg.cholesky(g[:,1:,1:])
    a,b = np.triu_indices(3)
    v = lower[:,a[:,None],a]*lower[:,b[:,None],b]+lower[:,a[:,None],b]*lower[:,b[:,None],a]
    v *= np.where(a==b,.5,1/np.sqrt(2.))
    return np.ascontiguousarray(v)


@njit(cache=_CACHE, parallel=True)
def _scale(values,indices,W,v):
    """Right normalization by column norm, common scale for the velocity block."""
    sizes = np.empty((len(values),2))
    for i in prange(len(values)):
        tmp = np.empty(6)
        temp = np.empty(4)
        for j in range(7):
            for c in range(4):
                for a in range(6):
                    val = 0.
                    for b in range(6):val += values[i,19+b*7+j,c]*v[i,b,a]
                    tmp[a] = val
                for a in range(6):values[i,19+a*7+j,c] = tmp[a]
        for a,b,start in ((0,19,0),(19,61,1)):
            s = 0.
            for u in range(a,b):
                w = W[indices[i,u if u<19 else (u-19)%7]]
                for c in range(4):
                    val = 0.
                    for d in range(4):val += w[c,d]*values[i,u,d]
                    temp[c] = val
                    s += val*val
                for c in range(4):values[i,u,c] = temp[c]
            # If the metric polarization is in the null space, then its
            # whole column is zero and is never driven in the solve.
            t = np.sqrt((1 if a==0 else 6)/s) if s>0. else 1.
            sizes[i,start] = t
            for u in range(a,b):
                for c in range(4):values[i,u,c] *= t
    return sizes


def _matrix(values,indices,n):
    count = len(values)
    ptr = np.empty(7*count+1,np.int32)
    ptr[:-1].reshape(count,7)[:] = 4*(61*np.arange(count)[:,None]+np.r_[0,19+7*np.arange(6)])
    ptr[-1] = values.size
    rows = np.empty(values.shape,np.int32)
    rows[:,:19] = 4*indices[:,:,None]+np.arange(4,dtype=np.int32)
    rows[:,19:].reshape(count,6,7,4)[:] = rows[:,None,:7]
    return csc_matrix((values.ravel(),rows.ravel(),ptr),shape=(4*n,7*count))


def _fit(A,b,reg=(.025,.25),iterations=18):
    """CGLS with a small preference for the unmodified ADM interpolant."""
    def sq(x):return np.einsum('i,i->',x,x)
    reg2 = np.tile(np.r_[reg[0]**2,np.full(6,reg[1]**2)],A.shape[1]//7)
    r = b.copy()
    p = A.T@r
    x = np.zeros_like(p)
    init = mag = sq(p)
    steps = 0
    for k in range(iterations):
        if mag <= init*1.e-16:break
        ap = A@p
        alpha = mag/(sq(ap)+np.einsum('i,i,i->',reg2,p,p))
        x += alpha*p
        r -= alpha*ap
        q = A.T@r-reg2*x
        new = sq(q)
        p = q+(new/mag)*p
        mag = new
        steps += 1
    if not np.isfinite(x).all():raise FloatingPointError('invalid coupled rim solve')
    return x.reshape(-1,7),dict(iterations=steps,
        linear_fraction=float(np.sqrt(sq(r)/sq(b))) if sq(b) else 0.)


def _detail(U,T,f,active,R,**kw):
    values,indices,pol,rows,g,base = _columns(U,T,f,active)
    W = _weights(U,base,rows,f)
    velocity = _velocity(g)
    sizes = _scale(values,indices,W,velocity)
    A = _matrix(values,indices,len(rows))
    b = -np.einsum('nij,nj->ni',W,R.reshape(4,-1)[:,rows].T).ravel()
    x,report = _fit(A,b,**kw)
    delta = np.zeros((20,len(x)))
    delta[:10] = (pol*(sizes[:,0]*x[:,0])[:,None]).T
    delta[14:] = np.einsum('nij,nj->in',velocity,x[:,1:])*sizes[:,1]
    return delta.reshape(20,-1,U.shape[-1]),W,rows,report


def initialize(U,T,f,active,**kw):
    """Fit fixed-stress Einstein residual and preserve the interpolated GH covector."""
    if __package__:from .rim_prolong import _retract
    else:from rim_prolong import _retract
    R,C = pr.collar(U,T,f)
    delta,W,rows,report = _detail(U,T,f,active,R,**kw)
    x,y = map(np.asarray,f['axes_xy'])
    bg = pr.metric(x[:,None],y[None,:],f['D'])[0][_A,_B][:,active,None]
    old = U[:,active]
    stride = max(1,16384//U.shape[-1])
    for i in range(0,old.shape[1],stride):
        u = slice(i,i+stride)
        old[:,u] = _retract(old[:,u],delta[:,u],bg[:,u])
    U[:,active] = old
    R1,C1 = pr.collar(U,T,f)
    # R_mu is independent of ∂_t g_0a, so complete these after the solve.
    g = (old[:10]+bg).reshape(10,-1).T[:,_S]
    a2 = (-1./np.linalg.inv(g)[:,0,0]).reshape(old.shape[1:])
    dv = a2*(C1[:,active]-C[:,active])
    dv[0] *= 2.
    U[10:14,active] += dv
    def sq(Y):
        residual = np.einsum('nij,nj->ni',W,Y.reshape(4,-1)[:,rows].T)
        return np.einsum('ij,ij->',residual,residual)
    ref = sq(R)
    report.update(frozen_fraction=float(np.sqrt(sq(R1)/ref)) if ref else 0.)
    return report



def correct(U,T,f,new):
    """Keep all inherited knots bitwise intact, with a two-cell analysis halo."""
    from zlib import crc32
    active = np.zeros(U.shape[1:3],bool)
    allowed = np.zeros_like(active)
    for axis,ids in enumerate(new):
        m = max(2,f['rim']['limits'][1-axis])
        np.moveaxis(active,axis,0)[ids,m:-m] = True
        np.moveaxis(allowed,axis,0)[ids] = True
    ij = np.nonzero(active)
    if any(i.min()<2 or i.max()+2>=n for i,n in zip(ij,active.shape)):
        raise ValueError('insufficient stencil support for coupled rim transfer')
    xy = tuple(slice(i.min()-2,i.max()+3) for i in ij)
    axes = [np.asarray(a)[s] for a,s in zip(f['axes_xy'],xy)]
    local = dict(f,axes_xy=axes)
    area = (slice(None),*xy)
    old = U[:,active]
    field = np.ascontiguousarray(U[area])
    report = initialize(field,np.ascontiguousarray(T[area]),local,active[xy])
    U[:,active] = field[:,active[xy]]
    diff = abs(old-U[:,active]).reshape(2,-1)
    return dict(method='adm-coupled-jacobian',indices=[a.tolist() for a in new],
                peak_increment=diff.max(1).tolist(),crc32=[crc32(b[allowed]) for b in U],
                **report)
