"""Reference spacetime in one collar chart (tau, x=s/h, y=theta, z=D*phi).

The rim is |x|,|y|<=L. On |y|<=L, continuing b=L-cos(x) by |x| gives
the two flat exterior half-annuli in polar coordinates. Beyond either
y-face use t=|y|-L, g=t/sqrt(1+4t²), B=t+(b-1)g, A=x-H*g²/2.
The flat metric is dA²+dB²+(1-B/D)² dz². The physical axial coordinate
has opposite orientations on the two faces. B is inward radial distance
from the rim radius D. The chart stops before B=D (the rotation axis).

H=b*b' inside |x|<=L. Its exterior extension below matches H, H_x and
H_xx at both x-seams for t>0. At t=0, A_t=B_x=0, A_x=1, B_t=b,
A_tt=-b*b', B_xt=b', so d_t gamma_xy vanishes and the metric is C¹.
The correction to A near a corner is O((delta²+t²)²), with continuous
second derivatives. No numerical blending of two metrics is required.

For |x|,|y|<=5 the chart is injective on each flat face. Indeed B_t>0.
For |x|<=L, H_x<=1+L²/8 and A_t B_x<=0, so the oriented Jacobian
J=A_x B_t-A_t B_x >= (1-(1+L²/8)/8)*(L-1). For L<x<=5, H>=0 since
delta²*t²/(delta²+t²)<=delta*t/2, and H_x<=1. Thus A_x>=7/8, B_t>=1,
A_t<=L*t/8, B_x<=1/2 and J>=7/8-L*t/16. Reflection gives x<-L.
A has the sign of x and increases at fixed B with derivative J/B_t.
For the physical D=2*pi/.18, B<=5-L+2 lies well before the axis.
"""
import numpy as np


L = np.pi/2


def _flat(x, t, b, bx, bxx):
    """A, B and analytic derivatives in the (x,t) meridian, t>0."""
    delta = np.abs(x)-L
    outside = delta > 0.
    sign = np.sign(x)
    q = 1./(delta*delta + t*t)
    u, v = delta*delta*q, t*t*q
    H = np.where(outside, x-sign*(.5*L)*delta**2*v, b*bx)
    Hx = np.where(outside, 1.-L*delta*v*v, bx*bx+b*bxx)
    Hxx = np.where(outside, -sign*L*v*v*(v-3*u), 3*bx*bxx-b*bx)
    Ht = np.where(outside, -sign*L*t*u*u, 0.)
    Htt = np.where(outside, -sign*L*u*u*(u-3*v), 0.)
    Hxt = np.where(outside, -4*L*(delta*t*q)**3, 0.)
    r = 1./np.sqrt(1.+4.*t*t)
    g, gt, gtt = t*r, r**3, -12.*t*r**5
    half = .5*g*g
    A = x-H*half
    Ax, At = 1.-Hx*half, -Ht*half-H*g*gt
    Axx, Axt = -Hxx*half, -Hxt*half-Hx*g*gt
    Att = -Htt*half-2*Ht*g*gt-H*(gt*gt+g*gtt)
    B = t+(b-1.)*g
    Bx, Bt = bx*g, 1.+(b-1.)*gt
    return (A, Ax, At, Axx, Axt, Att,
            B, Bx, Bt, bxx*g, bx*gt, (b-1.)*gtt)


def metric(x, y, D):
    """Return g[4,4,...] and (d_x g,d_y g)[2,4,4,...] for broadcast x,y."""
    x,y = np.broadcast_arrays(np.asarray(x,np.float64),np.asarray(y,np.float64))
    shape = x.shape
    x,y = x.ravel(),y.ravel()
    G = np.zeros((4,4,x.size))
    P = np.zeros((2,4,4,x.size))
    inside = np.abs(x)<=L
    bxx = np.where(inside, np.cos(x), 0.)
    b = np.where(inside, L-bxx, np.abs(x))
    bx = np.where(inside, np.sin(x), np.sign(x))
    c = np.cos(y)/D
    p = 1.+b*c
    G[0,0],G[1,1],G[2,2],G[3,3] = -1.,1.,b*b,p*p
    P[0,2,2],P[0,3,3],P[1,3,3] = 2*b*bx,2*p*bx*c,-2*p*b*np.sin(y)/D

    j = np.flatnonzero(np.abs(y)>L)
    if j.size:
        s = np.sign(y[j])
        _,a,d,e,f,k,B,u,v,w,m,n = _flat(x[j],np.abs(y[j])-L,b[j],bx[j],bxx[j])
        if not np.all((a*v-d*u>0.) & (B<D)):
            raise ValueError('Reference chart reaches the axis or loses orientation')
        p = 1.-B/D
        G[1,1,j] = a*a+u*u
        G[1,2,j] = G[2,1,j] = s*(a*d+u*v)
        G[2,2,j] = d*d+v*v
        G[3,3,j] = p*p
        P[0,1,1,j] = 2*(a*e+u*w)
        P[1,1,1,j] = 2*s*(a*f+u*m)
        P[0,1,2,j] = P[0,2,1,j] = s*(e*d+a*f+w*v+u*m)
        P[1,1,2,j] = P[1,2,1,j] = f*d+a*k+m*v+u*n
        P[0,2,2,j] = 2*(d*f+v*m)
        P[1,2,2,j] = 2*s*(d*k+v*n)
        P[0,3,3,j] = -2*p*u/D
        P[1,3,3,j] = -2*s*p*v/D
    return G.reshape(4,4,*shape), P.reshape(2,4,4,*shape)


# Caller supplies zero-initialized output registers and a validated chart.
cuda = r"""
__device__ __forceinline__ void reference(double x, double y, double D,
                                          double G[4][4], double P[2][4][4]) {
    const double ell=1.57079632679489661923132169163975;
    const double delta=fabs(x)-ell;
    double bx, bxx, b;
    if (delta<=0.) {
        sincos(x,&bx,&bxx);
        b=ell-bxx;
    } else {
        bx=copysign(1.,x);
        bxx=0.;
        b=fabs(x);
    }
    G[0][0]=-1.;
    const double t=fabs(y)-ell;
    if (t<=0.) {
        double sy,cy;
        sincos(y,&sy,&cy);
        const double c=cy/D, p=1.+b*c;
        G[1][1]=1.;
        G[2][2]=b*b;
        G[3][3]=p*p;
        P[0][2][2]=2.*b*bx;
        P[0][3][3]=2.*p*bx*c;
        P[1][3][3]=-2.*p*b*sy/D;
        return;
    }
    const double s=copysign(1.,y);
    double H,Hx,Ht,Hxx,Hxt,Htt;
    if (delta<=0.) {
        H=b*bx;
        Hx=bx*bx+b*bxx;
        Hxx=3.*bx*bxx-b*bx;
        Ht=Hxt=Htt=0.;
    } else {
        const double q=1./(delta*delta+t*t), r=delta*t*q;
        const double u=delta*delta*q, v=t*t*q;
        H=x-bx*(.5*ell)*delta*delta*v;
        Hx=1.-ell*delta*v*v;
        Hxx=-bx*ell*v*v*(v-3.*u);
        Ht=-bx*ell*t*u*u;
        Htt=-bx*ell*u*u*(u-3.*v);
        Hxt=-4.*ell*r*r*r;
    }
    const double r=1./sqrt(1.+4.*t*t);
    const double g=t*r, gt=r*r*r, gtt=-12.*t*gt*r*r;
    const double halfg=.5*g*g, p=1.-(t+(b-1.)*g)/D;
    const double a=1.-Hx*halfg, d=-Ht*halfg-H*g*gt;
    const double e=-Hxx*halfg, f=-Hxt*halfg-Hx*g*gt;
    const double k=-Htt*halfg-2.*Ht*g*gt-H*(gt*gt+g*gtt);
    const double u=bx*g, v=1.+(b-1.)*gt, w=bxx*g, m=bx*gt, n=(b-1.)*gtt;
    G[1][1]=a*a+u*u;
    G[1][2]=G[2][1]=s*(a*d+u*v);
    G[2][2]=d*d+v*v;
    G[3][3]=p*p;
    P[0][1][1]=2.*(a*e+u*w);
    P[1][1][1]=2.*s*(a*f+u*m);
    P[0][1][2]=P[0][2][1]=s*(e*d+a*f+w*v+u*m);
    P[1][1][2]=P[1][2][1]=f*d+a*k+m*v+u*n;
    P[0][2][2]=2.*(d*f+v*m);
    P[1][2][2]=2.*s*(d*k+v*n);
    P[0][3][3]=-2.*p*u/D;
    P[1][3][3]=-2.*s*p*v/D;
}
"""
