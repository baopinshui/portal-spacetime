"""Independent, unequal elastic responses in a neutral flat slab. SH polarization.
The final choice of equal responses has an exact triangular reduction instead.
"""
import numpy as np
from scipy.optimize import root
L=np.pi/2
d,mu1,mu2=12.,3.,1.5
M,N=2*mu1,2*mu2
delta=M-N
c1,c2=mu1/d,mu2/d
def det(w,ell,even=True):
    f=w*w
    p=np.sqrt(f-ell**2+0j)
    p=np.where(p.imag<0,-p,p)
    center=.5*(1/c1+1/c2)*f
    m=np.sqrt(center**2-f*(f-delta)/(c1*c2)+0j)
    y1=center+m
    y2=center-m
    q1=np.sqrt(y1-ell**2+0j)
    q2=np.sqrt(y2-ell**2+0j)
    g=np.sqrt(f-ell**2-delta+0j)
    def R(q):
        if even: return np.tan(q*L)/q
        return -1/np.tan(q*L)/q
    Z=-g*np.tan(g*L) if even else g/np.tan(g*L)
    h=delta*(y1*R(q2)-y2*R(q1))/(2*m)
    return (f*Z-1j*p*(f-delta)-ell**2*h)/(f-delta)
def get(w0,ell,even=True):
    def rhs(v):
        val=det(complex(*v),ell,even)
        return np.array([val.real,val.imag])
    sol=root(rhs,[w0.real,w0.imag],tol=1e-12)
    return complex(*sol.x),np.linalg.norm(sol.fun)

def verify(w,ell,e=True):
    f=w*w
    p=np.sqrt(f-ell**2+0j)
    assert p.imag>0
    k=np.sqrt(f-ell**2-delta+0j)
    m=np.array([M,-N])
    mu=np.array([mu1,mu2])
    H=np.diag(d/mu)@(np.eye(2)*f-np.outer([1.,1.],m))
    Y,S=np.linalg.eig(H)
    q=np.sqrt(Y-ell**2+0j)
    G=np.cos if e else np.sin
    Fc=np.sin if e else np.cos
    Fp=lambda q:q*(np.cos(q*L) if e else -np.sin(q*L))
    coefs=np.linalg.solve(S@np.diag(Fp(q)),np.array([1j*ell,1j*ell]))
    delta_res=0.
    for x in np.linspace(0.,L,30):
        gt=G(k*x)/G(k*L)
        gx=k*(-np.sin(k*x) if e else np.cos(k*x))/G(k*L)
        gxx=-k**2*gt
        gxxx=-k**2*gx
        phi=S@(coefs*Fc(q*x))
        phix=S@(coefs*q*(np.cos(q*x) if e else -np.sin(q*x)))
        phixx=S@(-q**2*coefs*Fc(q*x))
        phixxx=S@(-q**3*coefs*(np.cos(q*x) if e else -np.sin(q*x)))
        h=np.array([m@phix/f-1j*ell*gt,1j*ell*(m@phi)/f+gx])
        hx=np.array([m@phixx/f-1j*ell*gx,1j*ell*(m@phix)/f+gxx])
        hxx=np.array([m@phixxx/f-1j*ell*gxx,1j*ell*(m@phixx)/f+gxxx])
        xi=phi-m@phi/f
        xix=phix-m@phix/f
        xixx=phixx-m@phixx/f
        F=np.stack([h[0]+xix,h[1]+1j*ell*xi])
        div=hx[0]+1j*ell*h[1]
        divgrad=np.array([hxx[0]+1j*ell*hx[1],1j*ell*div])
        r0z=div+2*d*(xi[0]-xi[1])
        rij=divgrad-hxx+(ell**2-f)*h+F@m
        eq=mu*(div+xixx-ell**2*xi)+f*d*xi
        delta_res=max(delta_res,abs(r0z),max(abs(rij)),max(abs(eq)))
    vac=(f-delta)/f
    hvac=np.array([-1j*ell*vac,1j*p*vac])
    delta_res=max(delta_res,max(abs(h-hvac)),max(abs(F[0])),abs(hx[1]-1j*p*hvac[1]))
    rad=.3*w.imag
    ang=np.linspace(0,2*np.pi,129)
    values=det(w+rad*np.exp(1j*ang),ell,e)
    assert delta_res<1e-9 and abs(sum(np.angle(values[1:]/values[:-1]))/(2*np.pi)-1)<1e-6
    print(ell,e,w,'direct res',delta_res,'hvac',abs(hvac),'wind',sum(np.angle(values[1:]/values[:-1]))/(2*np.pi),'mindet',min(abs(values)))

def long_wave():
    # q=pi/(2L)=1. Use the regular small root of the uncoupled normal spectrum.
    b=c1+c2+delta
    f=2*c1*c2/(b+np.sqrt(b*b-4*c1*c2))
    y2=f*(f-delta)/(c1*c2)
    yp=((c1+c2)-(2*f-delta))/(c1*c2*(1-y2))
    g=np.sqrt(f-delta+0j)
    pred=delta/(L*c1*c2*(1-y2)*yp*(1+f*(np.tan(g*L)/g)**2))
    assert abs(pred.imag)<1e-12 and pred.real>0
    last=np.inf
    for ell in (.01,.003,.001):
        def eq(z):
            val=det(np.sqrt(f)+complex(*z)*ell**2,ell)
            return val.real,val.imag
        sol=root(eq,[.06,pred.real],tol=1.e-10)
        error=abs(sol.x[1]-pred.real)
        assert np.linalg.norm(sol.fun)<1e-9 and error<last
        last=error
        print('ell, Im omega/ell^2, analytic limit',ell,sol.x[1],pred.real)
    assert last<4.e-5


if __name__=='__main__':
    long_wave()
    for e,k,seed in [(True,.5,.6618+.0123j),(True,.7,.69686+.04878j),(True,1.7,1.4984+.075j)]:
        w,err=get(seed,k,e)
        assert err<1e-9
        verify(w,k,e)
        print('efold (ns)',.18/np.pi/299792458*1e9/w.imag,'wavelength (m)',.36/k)
    # Earlier double-density control, same sound speeds.
    d,mu1,mu2=24.,6.,3.
    M,N=2*mu1,2*mu2
    delta=M-N
    w,err=get(2.05864+.0917j,2.3)
    assert err<1e-9
    verify(w,2.3)
