"""Local chart for a cold moving rim, near either first contact point.

Inputs use metres, T=ct, t=T-T_contact and global laboratory X,Y,Z.
side=-1 is the lower mouth moving toward +Z, side=+1 the upper one.
The chart covers the inward half u>0 of each material branch. It preserves
both the physical circular outline and an exactly flat vacuum on p<0.
See logs/common/impact_geometry.md for the change of material coordinates.
"""
import numpy as np
from numba import njit

ETA=np.diag([-1.,1.,1.,1.])


def _points(t,xyz,side):
    xyz=np.asarray(xyz,dtype=np.float64)
    t=np.asarray(t,dtype=np.float64)
    if xyz.ndim<1 or xyz.shape[-1]!=3 or side not in (-1,1):
        raise ValueError('xyz needs a final axis of length 3 and side must be +/-1')
    if not (np.isfinite(xyz).all() and np.isfinite(t).all()):
        raise ValueError('finite time and position required')
    shape=np.broadcast_shapes(t.shape,xyz.shape[:-1])
    if t.size>1:
        t=np.broadcast_to(t,shape)
    if shape!=xyz.shape[:-1]:
        xyz=np.broadcast_to(xyz,shape+(3,))
    return shape,np.ascontiguousarray(t).reshape(-1),np.ascontiguousarray(xyz).reshape(-1,3)


@njit
def _locate(R,a,b,G,v,side,t,X,Y,Z):
    xlab=X
    X-=side*(.5*b)
    rho=np.hypot(X,Y)
    # Factor rho^2-R^2 at fixed X. This preserves both lens tips exactly
    # when Y=+/-sqrt((R-b/2)(R+b/2)), without moving the p=0 interface.
    if b==2.*R and abs(Y)<R:
        # On the central disk y is the independent label. The cusp has
        # x=O(y^2), so form the signed distance before adding the radius.
        q=np.sqrt((R-Y)*(R+Y))
        p=(xlab-side*(Y*Y)/(R+q))*(X-side*q)/(rho+R)
    elif abs(X)<=R:
        z=np.sqrt((R-X)*(R+X))
        p=(abs(Y)-z)*(abs(Y)+z)/(rho+R)
    else:
        p=rho-R
    u=a-G*(v*t+side*Z)
    w=np.hypot(p,u)
    inside=p>=0. and w<=a
    if inside and u<=0.:
        raise ValueError('inward impact chart ends at u=0')
    return inside,p,u,w,rho,X


@njit
def _meridian(h,a,p,u,w):
    """Signed s is side*s, theta<0. S_i=ds/dx^i, H_i=B dtheta/dx^i, i=u,p."""
    d=a-w
    z=d/h
    b=a-h*np.sin(z)
    # A = b'/b - 1/w. Use an odd series for z-sin(z) near the outer seam.
    z2=z*z
    delta=(z*z2*(1/6-z2*(1/120-z2*(1/5040-z2*(1/362880-z2/39916800))))
           if z<.125 else z-np.sin(z))
    A=(-2.*np.sin(.5*z)**2-h*delta/w)/b
    ratio=np.cos(z)/b
    b2=np.sin(z)/(h*b)
    Aw=b2-A*(ratio+1./w)
    # F = p^2 d^2 / (2(p^2+d^2)). Its Hessian alone is undefined at
    # the corner. A vanishes there to second order, so all AF jets vanish.
    n=p*p+d*d
    f=p*p/n if n>0. else 0.
    e=d*d/n if n>0. else 0.
    F=.5*p*p*e
    Fp=p*e*e
    Fw=-d*f*f
    shift=A*F
    s=w+shift
    sw=1.+Aw*F+A*Fw
    c,l=u/w,p/w
    S0,S1=c*sw,l*sw+A*Fp
    # p=B cos(theta) makes the azimuthal scale exactly rho on both sides.
    alpha=(d-shift)/h
    C=np.sin(alpha)
    B=a-h*C
    q=p/B
    if B<=p or S0<=0.:
        raise ValueError('degenerate inward material chart')
    m=np.sqrt((B-p)*(B+p))/B
    r=np.cos(alpha)/B
    k=p*r
    H0,H1=-k*S0/m,(1.-k*S1)/m
    result=(s,B,C,q,S0,S1,H0,H1)
    Aww=-ratio/h**2-b2*ratio-Aw*(ratio+1./w)-A*(Aw-2./w**2)
    sww=Aww*F+2.*Aw*Fw+A*f*f*(1.-4.*e)
    swp=Aw*Fp-4.*A*(f*e)*np.sqrt(f*e)
    spp=A*e*e*(1.-4.*f)
    S00=c*c*sww+l*l*sw/w
    S01=c*l*(sww-sw/w)+c*swp
    S11=l*l*sww+c*c*sw/w+2.*l*swp+spp
    # Differentiate H=(dp-k ds)/m, with dm=-(q/B) H. H=B dtheta
    # is a coframe, so its two mixed derivatives are distinct.
    rk=p*(C/(h*B)-r*r)
    k0,k1=rk*S0,r+rk*S1
    H00=(-k0*S0-k*S00+(q/B)*H0*H0)/m
    H01=(-k0*S1-k*S01+(q/B)*H0*H1)/m
    H10=(-k1*S0-k*S01+(q/B)*H1*H0)/m
    H11=(-k1*S1-k*S11+(q/B)*H1*H1)/m
    return result+(S00,S01,S11,H00,H01,H10,H11)


@njit
def _labels(R,a,b,h,G,v,side,t,xyz,labels,E,inside):
    du=(-G*v,0.,0.,-side*G)
    for n in range(len(xyz)):
        X,Y,Z=xyz[n]
        ok,p,u,w,rho,X=_locate(R,a,b,G,v,side,t[0 if t.size==1 else n],X,Y,Z)
        if not ok:
            continue
        s,B,C,q,S0,S1,H0,H1=_meridian(h,a,p,u,w)[:8]
        inside[n]=True
        labels[n,0],labels[n,1],labels[n,2]=side*s,-np.arccos(q),np.arctan2(Y,X)
        radial=(0.,X/rho,Y/rho,0.)
        for i in range(4):
            E[n,0,i]=side*(S0*du[i]+S1*radial[i])
            E[n,1,i]=H0*du[i]+H1*radial[i]
        E[n,2,1],E[n,2,2]=-Y/rho,X/rho


def frame(pair,t,xyz,side):
    """Return (labels, E, inside), with zeros outside this material branch.

    labels=(signed s in m, theta, phi in radians). E[...,3,4] has the
    orthonormal reference coframe (ds, B dtheta, rho dphi) on T,X,Y,Z.
    On inside, Q=inv(E[...,1:]) and the lab velocity is -Q @ E[...,0].
    This collar label order is left-handed relative to the laboratory.
    Reverse the last coframe vector if a positive spatial det Q is needed.
    """
    shape,t,xyz=_points(t,xyz,side)
    n=len(xyz)
    labels=np.zeros((n,3))
    E=np.zeros((n,3,4))
    inside=np.zeros(n,dtype=bool)
    _labels(pair.R,pair.a,pair.b,pair.h,pair.gamma,pair.v,float(side),t,xyz,labels,E,inside)
    return labels.reshape(shape+(3,)),E.reshape(shape+(3,4)),inside.reshape(shape)


@njit
def _assemble(R,limit,offset,h,G,v,side,t,xyz,g,dg,stress):
    du=(-G*v,0.,0.,-side*G)
    clock=(G,0.,0.,side*G*v)
    for n in range(len(xyz)):
        X,Y,Z=xyz[n]
        ok,p,u,w,rho,X=_locate(R,limit,offset,G,v,side,t[0 if t.size==1 else n],X,Y,Z)
        if not ok:
            g[n,0,0]=-1.
            g[n,1,1]=g[n,2,2]=g[n,3,3]=1.
            continue
        radial=(0.,X/rho,Y/rho,0.)
        az=(0.,-Y/rho,X/rho,0.)
        s,B,C,q,S0,S1,H0,H1,S00,S01,S11,H00,H01,H10,H11=_meridian(h,limit,p,u,w)
        # Meridional metric coefficients. Only dp changes direction in the lab.
        a=S0*S0+H0*H0-1.
        b=S0*S1+H0*H1
        c=S1*S1+H1*H1-1.
        au=2.*(S0*S00+H0*H00)
        ap=2.*(S0*S01+H0*H10)
        bu=S00*S1+S0*S01+H00*H1+H0*H01
        bp=S01*S1+S0*S11+H10*H1+H0*H11
        cu=2.*(S1*S01+H1*H01)
        cp=2.*(S1*S11+H1*H11)
        # The common first jet at either interface is exactly Minkowskian.
        if p==0. or w==limit:
            a=b=c=au=ap=bu=bp=cu=cp=0.
        # In the static orthonormal frame the spatial stresses are -J t0,t0,J.
        J=h*C/B
        t0=h*C*q/rho
        for i in range(4):
            Si=S0*du[i]+S1*radial[i]
            Hi=H0*du[i]+H1*radial[i]
            for j in range(i,4):
                Sj=S0*du[j]+S1*radial[j]
                Hj=H0*du[j]+H1*radial[j]
                uu=du[i]*du[j]
                up=du[i]*radial[j]+du[j]*radial[i]
                pp=radial[i]*radial[j]
                g[n,i,j]=g[n,j,i]=ETA[i,j]+(a*uu+b*up+c*pp)
                # The value-only specialization receives literal None
                # for both arrays. Numba drops the derivative/stress work.
                if dg is None:continue
                if stress is not None:
                    stress[n,i,j]=stress[n,j,i]=((J*t0-J-t0)*clock[i]*clock[j]-
                        J*t0*Si*Sj+t0*Hi*Hj+J*az[i]*az[j])/(h*h)
                gu=au*uu+bu*up+cu*pp
                if dg.shape[1]!=3:
                    dg[n,0,i,j]=dg[n,0,j,i]=du[0]*gu
                if dg.shape[1]>=3:
                    gp=ap*uu+bp*up+cp*pp
                    orient=((b*du[i]+c*radial[i])*az[j]+(b*du[j]+c*radial[j])*az[i])/rho
                    for k in range(1,4):
                        r=k+dg.shape[1]-4
                        dg[n,r,i,j]=dg[n,r,j,i]=du[k]*gu+radial[k]*gp+az[k]*orient


def _tables(pair,t,xyz,side,nd):
    shape,t,xyz=_points(t,xyz,side)
    n=len(xyz)
    g=np.zeros((n,4,4))
    dg=np.zeros((n,nd,4,4))
    stress=np.zeros_like(g)
    _assemble(pair.R,pair.a,pair.b,pair.h,pair.gamma,pair.v,float(side),t,xyz,g,dg,stress)
    return g.reshape(shape+(4,4)),dg.reshape(shape+(nd,4,4)),stress.reshape(shape+(4,4))


def cold(pair,t,xyz,side):
    """Full covariant g, dg[...,derivative,i,j] and total cold G_ij (m^-2).

    The returned source is 8 pi G_N T_ij/c^4, with both elastic phases.
    On p=0 its material-side trace is used. Vacuum values are exact.
    After contact this is a reference branch, not the coupled solution.
    """
    return _tables(pair,t,xyz,side,4)


def covariant(pair,t,xyz,side,*,spatial_gradient=False):
    """Metric at the given time, with optional material force derivatives.

    The Eulerian GH fields continue to use reference() and cold(), which
    also supply the incident Einstein tensor and the temporal derivative.
    """
    shape,t,xyz=_points(t,xyz,side)
    g=np.zeros((len(xyz),4,4))
    dg=np.zeros((len(xyz),3,4,4)) if spatial_gradient else None
    _assemble(pair.R,pair.a,pair.b,pair.h,pair.gamma,pair.v,float(side),t,xyz,g,dg,None)
    if spatial_gradient:return g.reshape(shape+(4,4)),dg.reshape(shape+(3,4,4))
    return g.reshape(shape+(4,4))


def reference(pair,t,xyz,side):
    """Contiguous (g, g_T, G, velocity_Z) for impact_gravity.rhs."""
    g,dg,stress=_tables(pair,t,xyz,side,1)
    return g,dg[...,0,:,:],stress,-side*pair.v
