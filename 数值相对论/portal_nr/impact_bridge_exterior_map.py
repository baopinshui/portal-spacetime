"""An analytic laboratory vacuum chart on the common collar clock.

With sigma the side of the laboratory point, define
W=gamma(d/2-v T0), u=|w|-W and f=q+u.  The mouth worldline in grid
coordinates is w=sigma W.  Its signed local axial coordinate is sigma u.
Away from both clock ramps f=0.  Everywhere outside the excisions

    T = T0 - gamma v f,   Z = w/gamma + sigma gamma v^2 f .

With overlap enabled, add the same correction on the opposite bank,
at u=-|w|-W and with the opposite sigma. The compact axial supports
then meet with three continuous derivatives. A disk and its moving
frame are unchanged as long as 2 W >= shoulder. Without lateral taper
the determinant is 1-4 (gamma v)^4 f'_+ f'_-, positive at v=1/2.
The single-bank map has determinant one. Its spatial derivative and its
time derivatives enter both the reference GH kernel and the tensor
transport. It is *not* a single laboratory T slice in the ramps.
"""
import numpy as np
if __package__:
    from . import impact_bridge as bridge, impact_atlas as at
else:
    import impact_bridge as bridge,impact_atlas as at


def W(r,s,Y=0.):
    p=r.pair
    return p.gamma*(.5*p.d-p.v*r.atlas.clock(s+r.offset(Y)))


def profile(r,u):
    """f through derivative 3; the central and distant plateaux are exact."""
    a=r.atlas
    p=r.pair
    x=np.asarray(u).ravel()
    t=abs(x)
    v,d,b=a.profile(t)
    width=a.shoulder-a.core
    j=np.where((t>a.core)&(t<a.shoulder),(t-a.core)/width,0.)
    c=60.*j*(1.-j)*(1.-2.*j)/width**2
    z=np.where((x>p.a)&(x<p.a+r.span),(x-p.a)/r.span,0.)
    ramp,ramp1,ramp2=bridge._outer_blend(x,p.a,r.span)
    ramp3=840.*z*(1.-z)*(1.-5.*z+5.*z*z)/r.span**3
    fac=2.*a.F0
    out=np.stack((a.F0+x-np.sign(x)*v-fac*ramp,
                  1.-d-fac*ramp1,-np.sign(x)*b-fac*ramp2,-c-fac*ramp3),axis=-1)
    out[(x<=-a.shoulder)|(x>=p.a+r.span)]=0.
    return out


def lateral(r):
    # Entire support of the opposite mouth and its stencil overlap.
    lo=r.pair.R-.5*r.pair.b+2.25*r.pair.a
    return lo,lo+2.*r.pair.a


def overlap(r):
    return bool(getattr(r.slicing,'overlap',False))


def limit(r):
    return (.5 if overlap(r) else 1.)*r.atlas.shoulder


def unfold(r,s,points,host):
    """One inward crossing. Return lifted points and d(source)/d(lift).

    The same inner-disk coordinates (x,Y,xi) continue across xi=0.
    An image on host sigma has X=x+sigma*b/2 and w=xi+sigma*W.
    Subtracting (sigma*b, 0, 2*sigma*W) therefore extends the opposite
    bank's coordinates through the cut, without changing s or xi.

    The Jacobian is evaluated at the donor. Its total s derivative
    there is zero because the donor keeps Y fixed, W_s is constant
    and W_Y depends only on Y. W_YY is needed for a full spatial jet.
    """
    p=r.pair
    Y=points[:,1]
    Q=points.copy()
    Q[:,0]-=host*p.b
    Q[:,2]-=2.*host*W(r,s,Y)
    L=np.broadcast_to(np.eye(4),(len(Q),4,4)).copy()
    L[:,3,0]=-2.*host*p.gamma**2*p.v
    L[:,3,2]=L[:,3,0]*r.slicing.profile(Y)[1]
    return Q,L


def opposite(r,w,y,sig,X):
    """Additional bank contribution before the transverse time shear.

    Return only nonzero rows. X is optional in the untapered interior.
    The same data drive the full laboratory Hessian and the GH time jets.
    """
    J=np.flatnonzero((abs(w)+y)<r.atlas.shoulder)
    p=r.pair
    sign=-sig[J]
    f,d,b,c=profile(r,-abs(w[J])-np.asarray(y).reshape(-1)[J]).T
    k=p.gamma**2*p.v
    row=np.zeros((len(J),4))
    row[:,0],row[:,3]=k,sign
    col=np.zeros_like(row)
    col[:,0],col[:,3]=-p.gamma*p.v,sign*p.gamma*p.v**2
    if X is not None:
        lo,hi=lateral(r)
        cut,dc,ddc=bridge._outer_blend(-sign*X[J],lo,hi-lo)
        dx=sign*dc
        xx=-ddc*f
        fx,bx,cx=f*dx,d*dx,b*dx
        f,d,b,c=(q*(1.-cut) for q in (f,d,b,c))
    else:
        xx=fx=bx=cx=np.zeros_like(f)
    grad=d[:,None]*row
    grad[:,1]+=fx
    hess=b[:,None,None]*row[:,None,:]*row[:,:,None]
    hess[:,1,:]+=bx[:,None]*row
    hess[:,:,1]+=bx[:,None]*row
    hess[:,1,1]+=xx
    jerk=k*k*c[:,None]*row
    jerk[:,1]+=k*k*cx
    return J,col,f,grad,hess,jerk


def jets(r,s,w,Y=0.,X=None):
    """T,Z pair, spacetime Jacobian and its first two s derivatives."""
    p=r.pair
    w=np.asarray(w).reshape(-1)
    sig=np.where(w<0.,-1.,1.)
    y=np.broadcast_to(W(r,s,Y),w.shape)
    if np.any(y<limit(r)):
        raise ValueError('the two clock ramps overlap; a single exterior transition is no longer valid')
    f,d,b,c=profile(r,abs(w)-y).T
    k=p.gamma**2*p.v
    col=np.column_stack((-p.gamma*p.v*np.ones_like(w),np.zeros_like(w),
                         np.zeros_like(w),sig*p.gamma*p.v**2))
    row=np.column_stack((k*np.ones_like(w),np.zeros_like(w),np.zeros_like(w),sig))
    if r.slicing is not None and X is not None:
        # Do not extend a mouth's time shoulder into the distant outside
        # of the other mouth. Turn off that coordinate change in vacuum.
        lo,hi=lateral(r)
        cut,dc,_=bridge._outer_blend(-sig*X,lo,hi-lo)
        dx=sig*dc
        fx,bx,cx=f*dx,d*dx,b*dx
        f,d,b,c=(t*(1.-cut) for t in (f,d,b,c))
    inc=col[:,:,None]*row[:,None,:]
    A=np.diag([p.gamma,1.,1.,1./p.gamma])+d[:,None,None]*inc
    B=(b*k)[:,None,None]*inc
    C=(c*k*k)[:,None,None]*inc
    if r.slicing is not None and X is not None:
        for T,co in zip((A,B,C),(fx,k*bx,k*k*cx)):T[:,:,1]+=col*co[:,None]
    T=r.atlas.clock(s+r.offset(Y))+col[:,0]*f
    Z=w/p.gamma+col[:,3]*f
    if overlap(r) and np.any(abs(w)+y<r.atlas.shoulder):
        xx=None if X is None else np.broadcast_to(X,w.shape)
        j,L,add,grad,hess,jerk=opposite(r,w,y,sig,xx)
        T[j]+=L[:,0]*add
        Z[j]+=L[:,3]*add
        A[j]+=L[:,:,None]*grad[:,None,:]
        B[j]+=L[:,:,None]*hess[:,None,:,0]
        C[j]+=L[:,:,None]*jerk[:,None,:]
        if np.any(np.linalg.det(A[j])<=0.):raise ValueError('reversed exterior clock')
    if r.slicing is not None:
        # d(old s)=d(new s)+H'(Y)dY. The Jacobian of this shear
        # is independent of s, including throughout the axial ramp.
        slope=r.slicing.profile(Y)[1]
        for jet in (A,B,C):jet[:,:,2]+=jet[:,:,0]*np.asarray(slope)[...,None]
    if np.any(A[:,3,3]<=abs(A[:,0,3])):raise ValueError('nonspacelike exterior chart')
    return (T,Z),A,B,C


def reference(r,s,w,Y=0.,X=None):
    _,A,B,C=jets(r,s,w,Y,X)
    eta=np.diag([-1.,1.,1.,1.])
    G=at.tensor(eta,A)
    v=B.swapaxes(-2,-1)@eta@A
    a=C.swapaxes(-2,-1)@eta@A
    if r.slicing is not None and np.any(np.linalg.inv(G)[:,0,0]>=0.):
        raise ValueError('exterior clock is not spacelike')
    return G,v+v.swapaxes(-1,-2),a+a.swapaxes(-1,-2)+2.*at.tensor(eta,B)


def _boosted(r,m,side):
    """Unboost the spatial derivatives, retaining the common s."""
    J,H=m
    L=r.pair.boost(-side)
    B=L@J
    G=np.einsum('ij,njkl->nikl',L,H,optimize=True)
    B[:,0]=np.eye(4)[0]
    B[:,3,0]=-side*r.pair.gamma**2*r.pair.v
    G[:,0]=0.
    G[:,:,0]=0.
    G[:,:,:,0]=0.
    return B,G


def collar(grid,s,X,*,geometry=True,side=None):
    """Physical collar points to (X,Y,w), dP and Hessian in grid units."""
    r=grid.rim
    p=r.pair
    if side is None:side=np.where(X[:,0]<0.,-1,1)
    _,rho,xi,valid=r.meridian(X)
    if not valid.all():raise ValueError('no Cartesian map through the curved core')
    phi=X[:,2]/p.R
    y=rho[:,0]*np.sin(phi)
    P=np.column_stack((rho[:,0]*np.cos(phi)+side*.5*p.b,y,side*W(r,s,y)+xi[:,0]))
    if not geometry:return P
    A=np.empty((len(X),4,4))
    H=np.empty((len(X),4,4,4))
    for m in (-1,1):
        j=side==m
        if not j.any():continue
        E,J,K=r.event(s,X[j],m)
        a,h=_boosted(r,(J,K),m)
        if r.slicing is not None:
            _,slope,second=r.slicing.profile(y[j])
            k=-m*p.gamma**2*p.v
            a[:,3]+=k*slope[:,None]*a[:,2]
            h[:,3]+=k*(second[:,None,None]*a[:,2,:,None]*a[:,2,None,:]+slope[:,None,None]*h[:,2])
        A[j]=a@grid.basis
        H[j]=np.einsum('nijk,ja,kb->niab',h,grid.basis,grid.basis,optimize=True)
        T,Z=jets(r,s,P[j,2],y[j],P[j,0])[0]
        if np.max(abs(E[:,0]-T))>1.e-13 or np.max(abs(E[:,3]-Z))>1.e-13:
            raise ValueError('collar halo crosses the opposite clock shoulder')
    return P,A,H


def disk(d,s,x,*,opposite_trace=False):
    r=d.grid.rim
    p=r.pair
    side=np.where(x[:,2]>=0.,1,-1)*(1 if d.outward else -1)
    if np.any(opposite_trace):
        if np.any(opposite_trace&(x[:,2]!=0.)):raise ValueError('only the cut has two traces')
        side=np.where(opposite_trace,-side,side)
    P=x.copy()
    P[:,0]+=side*p.b*.5
    P[:,2]+=side*W(r,s,x[:,1])
    A=np.broadcast_to(np.eye(4),(len(x),4,4)).copy()
    A[:,3,0]=-side*p.gamma**2*p.v
    if r.slicing is not None:
        _,b,c=r.slicing.profile(x[:,1])
        A[:,3,2]=A[:,3,0]*b
        H=np.zeros((len(x),4,4,4))
        H[:,3,2,2]=A[:,3,0]*c
        return P,A,H
    return P,A,None


def transition(B,H,C):
    """L=d(donor)/d(receiver), L_t including moving donor-grid advection."""
    I=np.linalg.inv(B)
    L=I@C
    if H is None:return L,None
    D=np.einsum('nijk,nk->nij',H,L[:,:,0])
    return L,-I@D@L


def disk_reference(d,s,mask):
    """Inner Cartesian disk with clock-adjusted stencil neighbours.

    Keep the active disk and both cut images unaltered. In its axial
    halo use the same moving common point as Graph.plan, with the
    *full* laboratory derivative along the moving receiver. The
    second time derivative of the reference enters only at active
    sites where the native disk background is stationary.
    """
    if mask is None:return d.ref
    P,B,_=disk(d,s,d.xyz[mask])
    _,J,H=d.grid.rim.slicing.lab_event(s,P)
    L=J@B
    D=np.einsum('nijk,nj,nkl->nil',H,B[:,:,0],B,optimize=True)
    eta=np.diag([-1.,1.,1.,1.])
    g,gt,t,a=d.ref
    g,gt=g.copy(),gt.copy()
    g[mask]=at.tensor(eta,L)
    v=D.swapaxes(1,2)@eta@L
    gt[mask]=v+v.swapaxes(1,2)
    if np.any(np.linalg.inv(g[mask])[:,0,0]>=0.):
        raise ValueError('nonspacelike inner halo')
    return g,gt,t,a
