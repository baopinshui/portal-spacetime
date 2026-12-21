"""Experimental discrete least-squares refinement at fixed spatial metric.

The momentum residual is affine in the six spatial velocities, even on
graded meshes, with fixed matter. Use the actual first-difference symbol
and its transpose. No continuum replacement of D1 D1 by a three-point D2.
"""
import numpy as np
from numba import njit,prange
if __package__:
    from .momentum_symbol import Symbol
    from .projection_fields import _axis
else:
    from momentum_symbol import Symbol
    from projection_fields import _axis

_SLOT=np.array([[0,1,2],[1,3,4],[2,4,5]])
_I,_J=np.triu_indices(3)
_CACHE=not __package__


@njit(parallel=True,nogil=True,cache=_CACHE)
def _apply(w,out,G,factor,Z,xw,yw,z,Nx,Ny,Nz):
    for t in prange(len(out)):
        p=np.int64(t)
        i,j,k=p//(Ny*Nz),p//Nz%Ny,p%Nz
        d=np.empty(6)
        for a in range(3):
            s=0.
            for l in range(6):s+=Z[p,a,l]*w[p,l]
            out[p,a]=s
        for a in range(3):
            if a==0:
                l,h=p-Ny*Nz,p+Ny*Nz
                m,b=xw[i,0],xw[i,1]
            elif a==1:
                l,h=p-Nz,p+Nz
                m,b=yw[j,0],yw[j,1]
            else:
                l,h=(p-1 if k else p+Nz-1),(p+1 if k+1<Nz else p+1-Nz)
                m,b=z,z
            for s in range(6):
                # w vanishes outside the compact support and on its rim.
                lo=w[l,s] if l>=0 and (a!=1 or j>0) else 0.
                hi=w[h,s] if h<len(w) and (a!=1 or j+1<Ny) else 0.
                d[s]=m*(w[p,s]-lo)+b*(hi-w[p,s])
            for u in range(3):
                if u==a:continue
                for v in range(3):
                    out[p,u]+=G[p,_SLOT[a,v]]*d[_SLOT[v,u]]
                    out[p,a]-=G[p,_SLOT[u,v]]*d[_SLOT[v,u]]
        for a in range(3):out[p,a]*=factor[p]


@njit(parallel=True,nogil=True,cache=_CACHE)
def _transpose(y,out,G,factor,Z,xw,yw,z,Nx,Ny,Nz):
    for t in prange(len(out)):
        p=np.int64(t)
        i,j,k=p//(Ny*Nz),p//Nz%Ny,p%Nz
        if i==0 or j==0 or i==Nx-1 or j==Ny-1:
            for s in range(6):out[p,s]=0.
            continue
        for s in range(6):
            out[p,s]=factor[p]*(y[p,0]*Z[p,0,s]+y[p,1]*Z[p,1,s]+y[p,2]*Z[p,2,s])
        for a in range(3):
            if a==0:
                l,h=p-Ny*Nz,p+Ny*Nz
                m,c,b=xw[i-1,1],xw[i,0]-xw[i,1],-xw[i+1,0]
            elif a==1:
                l,h=p-Nz,p+Nz
                m,c,b=yw[j-1,1],yw[j,0]-yw[j,1],-yw[j+1,0]
            else:
                l,h=(p-1 if k else p+Nz-1),(p+1 if k+1<Nz else p+1-Nz)
                m,c,b=z,0.,-z
            for side in range(3):
                if side==0:q,weight=l,m
                elif side==1:q,weight=h,b
                else:q,weight=p,c
                if weight==0.:continue
                weight*=factor[q]
                for u in range(3):
                    if u==a:continue
                    for v in range(3):
                        out[p,_SLOT[v,u]]+=weight*(G[q,_SLOT[a,v]]*y[q,u]-G[q,_SLOT[u,v]]*y[q,a])


@njit(parallel=True,nogil=True,cache=_CACHE)
def _weighted(r,vol,G,out,write):
    norm=0.
    for p in prange(len(r)):
        x,y,z=r[p,0],r[p,1],r[p,2]
        a=vol[p]*(G[p,0]*x+G[p,1]*y+G[p,2]*z)
        b=vol[p]*(G[p,1]*x+G[p,3]*y+G[p,4]*z)
        c=vol[p]*(G[p,2]*x+G[p,4]*y+G[p,5]*z)
        if write:out[p,0],out[p,1],out[p,2]=a,b,c
        norm+=a*x+b*y+c*z
    return norm


@njit(parallel=True,nogil=True,cache=_CACHE)
def _search(gradient,pre):
    norm=0.
    for p in prange(len(gradient)):
        for a in range(6):
            x=gradient[p,a]
            gradient[p,a]=x*pre[p,a]
            norm+=x*gradient[p,a]
    return norm


@njit(parallel=True,nogil=True,cache=_CACHE)
def _add(x,y,f):
    for p in prange(len(x)):
        for a in range(x.shape[1]):x[p,a]+=f*y[p,a]


class Momentum:
    def __init__(self,q,u,pad=.45):
        # One fixed rim of test points includes the effect of varying the
        # neighboring velocities. All remaining collar points are untouched.
        def region(x):
            loc=np.flatnonzero(abs(x)<=np.pi/2+pad)
            if len(loc)<3 or loc[0]<2 or loc[-1]>len(x)-3:
                raise ValueError('insufficient vacuum for momentum refinement')
            return slice(loc[0]-1,loc[-1]+2)
        x,y=region(q.x),region(q.y)
        self.index=(slice(None),x,y,slice(None))
        self.shape=u[self.index].shape[1:]
        self.sym=s=Symbol(q,u,x,y)
        self.ops=(s.G,s.factor,s.zero,_axis(q.x)[x],_axis(q.y)[y],.5/q.dz,*self.shape)

    def residual(self,R):
        """Convert covariant mixed R_i to the spatial covector S_i=alpha R_i."""
        r=R[1:][self.index].reshape(3,-1).T
        return np.ascontiguousarray(-.5*r/self.sym.factor[:,None])

    def solve(self,R,iterations):
        """Minimize ∫|S + A w|² sqrt(gamma) on a fixed Krylov budget."""
        s=self.sym
        r=-self.residual(R)
        wr,ap=np.empty_like(r),np.empty_like(r)
        g=np.empty((len(r),6))
        w,d=np.zeros_like(g),np.empty_like(g)
        history=[_weighted(r,s.vol,s.G,wr,True)**.5]
        prev=0.
        for k in range(iterations):
            _transpose(wr,g,*self.ops)
            gg=_search(g,s.pre)
            if gg==0.:break
            if k:_add(g,d,gg/prev)
            d,g=g,d
            _apply(d,ap,*self.ops)
            denom=_weighted(ap,s.vol,s.G,wr,False)
            if not np.isfinite(denom) or denom<=0.:
                raise FloatingPointError('nonpositive momentum search norm')
            step=gg/denom
            _add(w,d,step)
            _add(r,ap,-step)
            prev=gg
            history.append(_weighted(r,s.vol,s.G,wr,True)**.5)
        return w,history

    def update(self,u,w):
        """Change v_ij and compensate v_0µ analytically at fixed C_mu."""
        v=u[10:][self.index]
        b=self.sym.beta
        t=np.zeros_like(b)
        trace=np.zeros(len(w))
        for s,(i,j) in enumerate(zip(_I,_J)):
            v[s+4]+=w[:,s].reshape(self.shape)
            t[:,i]+=b[:,j]*w[:,s]
            if i!=j:t[:,j]+=b[:,i]*w[:,s]
            trace+=(1 if i==j else 2)*self.sym.G[:,s]*w[:,s]
        v[1:4]+=t.T.reshape(3,*self.shape)
        v[0]+=(np.einsum('ij,ij->i',t,b)-.25*trace/self.sym.factor**2).reshape(self.shape)
