"""Overlap of the two Cartesian vacuum charts with the portal collar.

Units are h. X=rho*cos(z/D), Y=rho*sin(z/D). Sheet 0 occupies x>0,
sheet 1 occupies x<0. On the inner disk Z=0, rho<D the two banks are
distinct events. We choose the Z -> 0+ representative on the supplied
sheet, so the positive y bank has sheet 0 and the negative y bank has
sheet 1. Crossing this disk requires changing sheets.

J in each function differentiates its output coordinates with respect
to its input coordinates. It is the one-sided derivative on a disk bank.
The rotation axis is regular in Cartesian coordinates alone but does not
belong to the overlap. The curved solid interior has no flat embedding.
"""
import numpy as np

if __package__:
    from .geometry import L
    from .far_chart import MAX_X
else:
    from geometry import L
    from far_chart import MAX_X


def _arrays(*args):
    values=np.broadcast_arrays(*(np.asarray(x,dtype=float) for x in args))
    if not all(np.isfinite(x).all() for x in values) or np.any(values[-1]<=0.):
        raise ValueError('finite coordinates and positive D required')
    return values[0].shape,tuple(x.ravel() for x in values)


def _face(x,t):
    """First-derivative subset of geometry._flat, continuous at the corner."""
    delta=np.abs(x)-L
    ext=delta>0.
    c=np.where(ext,0.,np.cos(x))
    b=np.where(ext,np.abs(x),L-c)
    bx=np.where(ext,np.sign(x),np.sin(x))
    t2=t*t
    d2=delta*delta
    den=d2+t2
    # At delta=t=0 the correction and both first derivatives vanish.
    v=np.divide(t2,den,out=np.zeros_like(t),where=ext)
    u=np.divide(d2,den,out=np.zeros_like(t),where=ext)
    H=np.where(ext,x-.5*L*bx*d2*v,b*bx)
    Hx=np.where(ext,1.-L*delta*v*v,bx*bx+b*c)
    Ht=-L*bx*t*u*u
    r=1./np.sqrt(1.+4.*t2)
    g,gt=t*r,r*r*r
    half=.5*g*g
    return (x-H*half,t+(b-1.)*g,1.-Hx*half,-Ht*half-H*g*gt,
            bx*g,1.+(b-1.)*gt)


def _meridian(x,y,D):
    # Half-annuli use polar coordinates around the rim.
    u=np.abs(x)
    t=np.abs(y)-L
    face=t>=0.
    if np.any((~face)&(u<L)) or np.any(u>MAX_X):
        raise ValueError('outside certified vacuum overlap')
    c,s=np.cos(y),np.sin(y)
    rho,Z=D+u*c,x*s
    rx,ry=np.sign(x)*c,-u*s
    zx,zy=s,x*c
    if np.any(face):
        sign=np.sign(y[face])
        A,B,ax,at,bx,bt=_face(x[face],t[face])
        rho[face]=D[face]-B
        Z[face]=sign*A
        rx[face],ry[face]=-bx,-sign*bt
        zx[face],zy[face]=sign*ax,at
    det=rx*zy-ry*zx
    if not np.all((rho>0.)&(det>0.)):
        raise ValueError('collar reaches the axis or loses orientation')
    return rho,Z,rx,ry,zx,zy,det


def forward(x,y,z,D):
    """Return sheet, X, Y, Z, d(X,Y,Z)/d(x,y,z) for broadcast inputs."""
    shape,(x,y,z,D)=_arrays(x,y,z,D)
    sheet=((x<0.)|((x==0.)&(y<0.))).astype(np.int8)
    rho,Z,rx,ry,zx,zy,_=_meridian(x,y,D)
    c,s=np.cos(z/D),np.sin(z/D)
    X,Y=rho*c,rho*s
    J=np.empty((x.size,3,3))
    J[:,0,0],J[:,0,1],J[:,0,2]=c*rx,c*ry,-Y/D
    J[:,1,0],J[:,1,1],J[:,1,2]=s*rx,s*ry,X/D
    J[:,2,0],J[:,2,1],J[:,2,2]=zx,zy,0.
    return sheet.reshape(shape),X.reshape(shape),Y.reshape(shape),Z.reshape(shape),J.reshape(shape+(3,3))


def _solve_face(A,B):
    """Recover u=|x|, t=|y|-L on a face with positive inward depth B.

    The map is monotone in u at fixed B (see far_chart). At large depth
    seed u with the root of A=u+L*(u-L)^2/16, an upper envelope of A(u,t)
    on u>L. Near the seam use A itself. Since g(t)<=min(t,1/2), for b>=1
    the initial t lies on the lower side of the exact B(t) inverse.
    A fixed number of Newton updates uses the analytic 2x2 Jacobian.
    """
    d=np.maximum(A-L,0.)
    lower=A-d+2.*d/(1.+np.sqrt(1.+.25*L*d))
    u=np.where((B>1.5*lower)|(A>MAX_X),lower,A)
    b=np.where(u>L,u,L-np.cos(u))
    t=np.where(b>1.,np.maximum(B/b,B-.5*(b-1.)),B)
    for _ in range(7):
        a,p,ax,at,bx,bt=_face(u,t)
        det=ax*bt-at*bx
        if not np.all(det>0.):raise ValueError('outside invertible vacuum face')
        da,db=A-a,B-p
        u+=(bt*da-at*db)/det
        t+=(ax*db-bx*da)/det
    a,p,*_=_face(u,t)
    tol=32.*np.finfo(float).eps*(1.+A+B)
    if not np.all((u>=0.)&(t>0.)&(abs(a-A)<=tol)&(abs(p-B)<=tol)):
        raise ValueError('vacuum face inverse residual')
    return u,t


def inverse(sheet,X,Y,Z,D):
    """Return x, y, z in [0,2*pi*D), d(x,y,z)/d(X,Y,Z) on the overlap."""
    shape,(sheet,X,Y,Z,D)=_arrays(sheet,X,Y,Z,D)
    if not np.all((sheet==0.)|(sheet==1.)):raise ValueError('Cartesian sheet must be 0 or 1')
    rho=np.hypot(X,Y)
    if np.any(rho==0.):raise ValueError('rotation axis has no collar azimuth')
    c,s=X/rho,Y/rho
    phi=np.mod(np.arctan2(Y,X),2.*np.pi)
    z=np.mod(phi*D,2.*np.pi*D)
    sign=1.-2.*sheet
    dr=rho-D
    # Roundoff in hypot(D*cos(phi),D*sin(phi)) must not move a face
    # point into the curved solid. Snap only these analytic chart seams.
    tol=8.*np.finfo(float).eps*D
    seam=np.abs(dr)<=tol
    polar=dr>tol
    face=~(seam|polar)
    u=np.abs(Z)
    radius=np.hypot(dr[polar],Z[polar])
    u[polar]=np.where(abs(radius-L)<=tol[polar],L,radius)
    y=sign*np.where(Z<0.,-L,L)
    y[polar]=np.arctan2(sign[polar]*Z[polar],dr[polar])
    if np.any(face):
        u[face],t=_solve_face(u[face],-dr[face])
        y[face]=np.sign(y[face])*(L+t)
    # At the numerical end of the certified interval the inverse can
    # round a valid endpoint a few ulps outside MAX_X.
    u=np.where(abs(u-MAX_X)<=32.*np.spacing(MAX_X),MAX_X,u)
    x=sign*u
    _,_,rx,ry,zx,zy,det=_meridian(x,y,D)
    J=np.empty((x.size,3,3))
    J[:,0,0],J[:,0,1],J[:,0,2]=c*zy/det,s*zy/det,-ry/det
    J[:,1,0],J[:,1,1],J[:,1,2]=-c*zx/det,-s*zx/det,rx/det
    J[:,2,0],J[:,2,1],J[:,2,2]=-s*D/rho,c*D/rho,0.
    return x.reshape(shape),y.reshape(shape),z.reshape(shape),J.reshape(shape+(3,3))
