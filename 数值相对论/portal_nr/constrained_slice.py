"""Constrained slice experiment. No time evolver or archive is invoked.

In the default York chart the active rows have one conformal and three York
potentials each. The lapse, shift, mean curvature and discrete TT content
are held fixed. The Dirichlet conformal value outside the mask is zero.
The longitudinal tensor has a one-stencil extension; exterior residuals
are deliberately reported. This is a local elliptic boundary experiment.
"""
from time import perf_counter
import numpy as np
import scipy.sparse as sp
from scipy.sparse import linalg as sla

if __package__:
    from . import projection_residual as pr, rim_fit
else:
    import projection_residual as pr, rim_fit

_I,_J = np.triu_indices(3)
_T = np.array([1.,0.,0.,1.,0.,1.])
_TF = np.eye(6)-np.outer(_T,_T)/3.


def _blocks(a):
    """Sparse diagonal of rectangular blocks."""
    n,m,k = a.shape
    return sp.bsr_matrix((a,np.arange(n),np.arange(n+1)),shape=(n*m,n*k)).tocsr()


def _norm(a):
    return float(np.sqrt(np.einsum('i,i->',a.ravel(),a.ravel())))


def _extended(mask):
    result = mask.copy()
    for axis in range(3):
        result |= np.roll(mask,1,axis)|np.roll(mask,-1,axis)
    return result


def _selection(U,active):
    if active is None:
        active = np.zeros(U.shape[1:3],bool)
        active[3:-3,3:-3] = True
    active = np.asarray(active,dtype=bool)
    if active.shape==U.shape[1:3]:
        active = np.broadcast_to(active[...,None],U.shape[1:])
    if active.shape!=U.shape[1:] or not active.any():
        raise ValueError('expected a nonempty (nx,ny) or (nx,ny,nz) active mask')
    if (active[:2].any() or active[-2:].any() or active[:,:2].any() or active[:,-2:].any()):
        raise ValueError('leave at least two transverse layers outside active rows')
    return active


def _derivatives(rows,shape,w):
    """Derivative at donor sites from all grid points, z periodic."""
    N = np.prod(shape)
    ids = np.unravel_index(rows,shape)
    for a in range(3):
        u = np.asarray(ids).copy()
        u[a] = (ids[a]-1)%shape[a]
        left = np.ravel_multi_index(u,shape)
        u[a] = (ids[a]+1)%shape[a]
        right = np.ravel_multi_index(u,shape)
        if a==2:
            l = r = np.full(len(rows),w[a][0])
        else:
            l,r = w[a][ids[a],:2].T
        yield sp.csr_matrix((np.stack((-l,l-r,r),axis=1).ravel(),
                             np.stack((left,rows,right),axis=1).ravel(),
                             np.arange(0,3*len(rows)+1,3)),shape=(len(rows),N))


def _lie(U,rows,active,shape,w,base,grad,beta):
    """Lie_beta(gamma) and its exact variation for dgamma=gamma0 d(exp(phi)).

    The discrete expression uses partial_i g_0j + partial_j g_0i
    - beta^k (partial_i gamma_jk + partial_j gamma_ik - partial_k gamma_ij).
    With this connection the ADM split uses the same D_i as the constraints.
    """
    nz = shape[-1]
    data = U[:10].reshape(10,-1).T
    P = data[active]+base[:,active//nz].T
    L = np.zeros((len(rows),6))
    pieces = []
    for a,D in enumerate(_derivatives(rows,shape,w)):
        jet = D@data
        if a<2:jet += grad[a][:,rows//nz].T
        jet = jet[:,pr._S]
        shift = jet[:,0,1:]-np.einsum('nij,nj->ni',jet[:,1:,1:],beta)
        L += (beta[:,a,None]*jet[:,1+_I,1+_J]+
              shift[:,_J]*(_I==a)+shift[:,_I]*(_J==a))
        sub = D[:,active].tocoo()
        p = P[sub.col][:,pr._S]
        b = beta[sub.row]
        r = p[:,0,1:]-np.einsum('nij,nj->ni',p[:,1:,1:],b)
        val = sub.data[:,None]*(b[:,a,None]*p[:,1+_I,1+_J]+r[:,_J]*(_I==a)+r[:,_I]*(_J==a))
        index = (6*sub.row[:,None]+np.arange(6)).ravel()
        pieces.append(sp.csr_matrix((val.ravel(),(index,np.repeat(sub.col,6))),
                                    shape=(6*len(rows),len(active))))
    return L,sum(pieces)


class _Slice:
    def __init__(self,U,f,active,mode):
        self.U0,self.f,self.mode = U,f,mode
        self.shape = shape = U.shape[1:]
        self.mask = _selection(U,active)
        self.rows = rows = np.flatnonzero(self.mask)
        self.n = n = len(rows)
        self.support = _extended(self.mask)
        self.ids = ids = np.flatnonzero(self.support)
        self.ext = _extended(self.support)&~self.mask
        self.ext[[0,-1]] = False
        self.ext[:,[0,-1]] = False
        self.source = np.full(self.mask.size,-1,np.int32)
        self.source[ids] = np.arange(len(ids),dtype=np.int32)
        self.core = k = self.source[rows]
        self.x,self.y = x,y = tuple(map(np.asarray,f['axes_xy']))
        self.w = (pr._axis(x,len(x)),pr._axis(y,len(y)),pr._weights(f['spacing'][3]))
        bg,grad = pr.metric(x[:,None],y[None,:],f['D'])
        self.base = bg[pr._A,pr._B].reshape(10,-1)
        self.grad = np.ascontiguousarray(grad[:,pr._A,pr._B]).reshape(2,10,-1)
        g = (U[:10,self.support].T+self.base[:,ids//shape[-1]].T)[:,pr._S]
        h = g[:,1:,1:]
        inv = np.linalg.inv(h)
        beta = np.einsum('nij,nj->ni',inv,g[:,0,1:])
        self.a2 = a2 = np.einsum('ni,ni->n',beta,g[:,0,1:])-g[:,0,0]
        if not (a2>0.).all():raise FloatingPointError('non-spacelike slice')
        self.pol = pol = g[:,pr._A,pr._B].copy()
        pol[:,0] += a2
        self.h = h[:,_I,_J]
        lie,self.D = _lie(U,ids,rows,shape,self.w,self.base,self.grad,beta)
        self.v0 = v0 = U[14:,self.support].T.copy()
        K = v0-lie
        trace = np.einsum('ni,ni->n',K,inv[:,_I,_J]*np.where(_I==_J,1.,2.))
        self.mean = (trace/3)[:,None]*self.h
        self.shear = K-self.mean
        i,j,_ = np.unravel_index(ids,shape)
        vol = np.sqrt(np.linalg.det(h))*np.gradient(x)[i]*np.gradient(y)[j]
        # Equilibrate Einstein rows in the normal frame. No approximation to
        # the constraints is introduced by this nonsingular row operation.
        W = np.zeros((n,4,4))
        W[:,0,0] = 1.
        W[:,0,1:] = -beta[k]
        W[:,1:,1:] = np.sqrt(a2[k,None,None])*np.linalg.inv(np.linalg.cholesky(h[k]))
        W *= np.sqrt(vol[k,None,None])
        self.W = _blocks(W)
        self.vbasis = rim_fit._velocity(g)*np.sqrt(a2/vol)[:,None,None]
        self.L = None
        if self.mode=='minimum':
            # Comparator: all six orthonormal velocity components, not
            # constrained to the trace-free longitudinal subspace. Measure
            # the log-conformal increment on the physical derivative scale.
            self.L = _blocks(self.vbasis)
            dx = np.gradient(x)[i[k]]
            dy = np.gradient(y)[j[k]]
            dz = f['spacing'][3]
            r2 = inv[k,0,0]/dx**2+inv[k,1,1]/dy**2+inv[k,2,2]/dz**2
            self.scalar = 1./np.sqrt(vol[k]*r2)
        self.idx = np.arange(4*n).reshape(n,4)
        self.perm = np.column_stack((np.arange(n),n+np.arange(3*n).reshape(n,3))).ravel()

    def derivative(self,U,T,scale):
        """Linearization in (conformal exponent, unrestricted d_tau gamma)."""
        n = len(self.ids)
        values = np.zeros((n,61,4))
        ix = np.zeros((n,19),np.int32)
        pol = np.ascontiguousarray(self.pol*scale[:,None])
        rim_fit._assemble(U.reshape(20,-1),T.reshape(10,-1),self.base,self.grad,
                          *self.w,*self.shape[1:],self.rows,self.source,pol,values,ix)
        A = rim_fit._matrix(values,ix,self.n)
        A.eliminate_zeros()
        A = self.W@A
        g = A[:,7*self.core]
        v = A[:,(7*np.arange(n)[:,None]+np.arange(1,7)).ravel()]
        return g,v

    def chart(self,x):
        """Return metric and spatial time derivative on the full input grid."""
        U = self.U0.copy()
        phi = np.zeros(len(self.ids))
        if self.mode=='minimum':
            phi[self.core] = x[:self.n]*self.scalar
            coeff = x[self.n:]
        else:
            phi[self.core] = x[:,0]
            coeff = x[:,1:].ravel()
        q = np.expm1(phi)
        z = np.expm1(-.5*phi)
        if self.L is None:
            d = np.zeros_like(self.v0)
        else:
            d = (self.L@coeff).reshape(-1,6)
        # Restoring the ADM trace exactly also keeps the original TT tensor
        # in conformal variables, up to addition of an adjoint divergence.
        U[:10,self.support] += (self.pol*q[:,None]).T
        V = (self.D@q[self.core]).reshape(-1,6)
        V += q[:,None]*self.mean+z[:,None]*self.shear+(1.+z[:,None])*d
        U[14:,self.support] += V.T
        return U,1.+q,1.+z,d

    def linearize(self,U,T,exp,decay,d):
        G,V = self.derivative(U,T,exp)
        if self.L is None:
            # Select exactly three longitudinal potentials: the adjoint of
            # the *actual discrete* momentum operator at the reference state.
            # For trace-free Q in ker(J_M), <Q,L lambda>_gamma vanishes.
            basis = self.vbasis@_TF if self.mode=='york' else self.vbasis
            sigma = _blocks(basis@basis.transpose(0,2,1))
            self.L = sigma@V[self.idx[:,1:].ravel()].T
        k = self.core
        diag = exp[:,None]*self.mean-.5*decay[:,None]*(self.shear+d)
        row = (6*k[:,None]+np.arange(6)).ravel()
        trace = sp.csr_matrix((diag[k].ravel(),(row,np.repeat(np.arange(self.n),6))),
                              shape=self.D.shape)
        H = G+V@(self.D@sp.diags(exp[k])+trace)
        M = V@self.L.multiply(np.repeat(decay,6)[:,None])
        if self.mode=='minimum':
            return sp.hstack([H@sp.diags(self.scalar),M],format='csr')
        return sp.hstack([H,M],format='csr')[:,self.perm]

    def complete(self,U,C):
        # G^0_mu does not depend on d_tau g_0a. Supply exact GH gauge data
        # on the changed tensor stencil after the Einstein solve.
        m = self.ext|self.mask
        g = (U[:10,m].T+self.base[:,np.flatnonzero(m)//self.shape[-1]].T)[:,pr._S]
        dv = C[:,m]*(-1./np.linalg.inv(g)[:,0,0])
        dv[0] *= 2.
        U[10:14,m] += dv


def _solve_step(A,b,preconditioner,max_krylov):
    if A.shape[1]!=A.shape[0]:
        # Minimum norm *increment* in an enlarged tangent space. Row scaling
        # conditions the solve without changing its zero-defect solutions.
        weight = 1./np.sqrt(np.asarray(A.multiply(A).sum(1)).ravel())
        B = sp.diags(weight)@A
        r = weight*b
        h,flag,it,*_ = sla.lsmr(B,r,atol=1.e-10,btol=1.e-10,maxiter=max_krylov)
        return h,None,int(it),0 if flag==1 else int(flag)
    diagonal = np.sqrt(abs(A.diagonal()))
    if not (diagonal>0.).all():raise FloatingPointError('degenerate elliptic diagonal')
    D = sp.diags(1./diagonal)
    B = (D@A@D).tocsc()
    r = D@b
    if preconditioner is None:
        # Only the preconditioner drops tiny entries. The Krylov operator
        # and the nonlinear residual always see the full derivative stencil.
        pre = B.copy()
        pre.data[abs(pre.data)<.001] = 0.
        pre.eliminate_zeros()
        preconditioner = sla.spilu(pre,permc_spec='NATURAL',diag_pivot_thresh=.1,
                                   drop_tol=.003,fill_factor=6)
    M = sla.LinearOperator(B.shape,matvec=preconditioner.solve,dtype=float)
    hist = []
    h,flag = sla.gmres(B,r,rtol=1.e-8,M=M,restart=min(max_krylov,30),
                       maxiter=max_krylov,callback=hist.append,callback_type='legacy')
    return D@h,preconditioner,len(hist),int(flag)


def solve(U,T,info,*,active=None,tol=1.e-6,max_newton=5,max_krylov=80,
          mode='york',redeposit=None):
    """Return (new FP64 frame, JSON-compatible report), leaving U and T intact.

    active selects equation rows, with at least two unused transverse layers.
    redeposit(frame) can return a fresh full covariant stress tensor after
    each nonlinear step. The resulting method is quasi-Newton in that case.
    tol is relative to the initial weighted active L2 residual.

    mode='york' keeps the trace of K fixed and preserves TT content in the
    reference conformal variables. mode='trace' relaxes the trace restriction.
    mode='minimum' allows all six spatial slopes and compares minimum-norm
    linearized increments. A nonconverged candidate is returned with status
    and the complete residual history; it is not an accepted time step.
    """
    begin = perf_counter()
    if mode not in ('york','trace','minimum'):raise ValueError('unknown constraint chart')
    if (U.dtype!=np.float64 or T.dtype!=np.float64 or U.shape[0]!=20 or T.shape!=U[:10].shape
        or not 0.<tol<1. or max_newton<1 or max_krylov<1):
        raise ValueError('expected FP64 metric + covariant stress, positive budgets and tolerance')
    S = _Slice(U,info,active,mode)
    x = np.zeros(S.n+6*len(S.ids) if mode=='minimum' else (S.n,4))
    lu = None
    log = []
    for step in range(max_newton+1):
        Y,e,z,d = S.chart(x)
        if step and redeposit is not None:T = redeposit(Y)
        R,C = pr.collar(Y,T,info)
        b = -S.W@R[:,S.mask].T.ravel()
        err = _norm(b)
        if step==0:
            initial = err
            gauge = C.copy()
        def rms(a,mask):return _norm(a[:,mask])/np.sqrt(mask.sum()) if mask.any() else 0.
        entry = dict(step=step,weighted=err,active_rms=float(rms(R,S.mask)),
                     outer_rms=float(rms(R,S.ext)),active_max=float(abs(R[:,S.mask]).max()),
                     outer_max=float(abs(R[:,S.ext]).max(initial=0.)),wall_s=perf_counter()-begin)
        log.append(entry)
        if err<=tol*initial or step==max_newton:break
        start = perf_counter()
        A = S.linearize(Y,T,e,z,d)
        entry['assembly_s'] = perf_counter()-start
        start = perf_counter()
        h,lu,it,flag = _solve_step(A,b,lu,max_krylov)
        entry.update(linear_s=perf_counter()-start,krylov=it,linear_status=flag,
                     linear_relative=_norm(A@h-b)/err)
        x += h.reshape(x.shape)
    S.complete(Y,C-gauge)
    report = dict(mode=mode,converged=bool(err<=tol*initial),iterations=step,active=S.n,
                  initial=initial,final=err,relative=err/initial if initial else 0.,
                  max_phi=float(abs(np.log(e)).max()),max_dg=float(abs(Y[:10]-U[:10]).max()),
                  max_dv=float(abs(Y[10:]-U[10:]).max()),history=log,wall_s=perf_counter()-begin)
    return Y,report
