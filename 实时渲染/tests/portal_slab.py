"""Flat-space free slab diagnostics. Even diagonal amplitudes, exp(i ell y - i omega t).
Coordinates in h, energy density C_G/h^2. Outgoing vacuum on both sides by default.
The two free surfaces move independently. Their density jumps source R_zz.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import root
from portal_incremental import DENSITY, MU, LAME, SOUND, L
d=DENSITY
m=MU


@dataclass(frozen=True)
class Law:
    la: float
    cf: float

    def constants(self):
        cb=(self.la+2*m)/d
        K=self.la+2*m/3
        return self.la, self.cf, cb, (d+3*K)/2, d*(1+3*self.cf)/2


MIXTURE=Law(LAME,SOUND**2)
ONE_SCALAR=Law(0.,1.)


def scalar(k2,law=MIXTURE):
    la,cf,cb,A,B=law.constants()
    return np.array([[cb*k2+2*m-A,A],[2*m-B,cf*k2+B]])


def basis(omega,ell,law=MIXTURE):
    la,cf,cb,A,B=law.constants()
    w2=omega**2
    # TT, shear, two compressional modes of the infinite neutral mixture.
    a=cb*cf
    b=cb*(B-w2)+cf*(2*m-A-w2)
    c=(B-w2)*(2*m-A-w2)-A*(2*m-B)
    discr=np.sqrt(b*b-4*a*c+0j)
    k2=np.array([w2-2*m,(w2-2*m)*d/m,(-b+discr)/(2*a),(-b-discr)/(2*a)],complex)
    q=np.sqrt(k2-ell**2)
    xx,yy,zz,xy,F=np.zeros((5,4),complex)
    xx[0]=ell**2/k2[0]
    yy[0]=q[0]**2/k2[0]
    zz[0]=-1
    xy[0]=-q[0]*ell/k2[0]
    xx[1]=-2*q[1]*ell/k2[1]
    yy[1]=-xx[1]
    xy[1]=(q[1]**2-ell**2)/k2[1]
    for j in (2,3):
        tf=(w2-cb*k2[j]-2*m+A)/A
        psi=d*(1-tf)/(2*k2[j])
        xx[j]=q[j]**2/k2[j]-psi
        yy[j]=ell**2/k2[j]-psi
        zz[j]=-psi
        xy[j]=q[j]*ell/k2[j]
        F[j]=tf-3*psi
    return k2,q,xx,yy,zz,xy,F


def matrix(omega,ell,law=MIXTURE,impedance=1.,length=L):
    la,cf=law.la,law.cf
    k2,q,xx,yy,zz,xy,F=basis(omega,ell,law)
    C=np.cos(q*length)
    S=np.sin(q*length)
    p=np.sqrt(omega**2-ell**2+0j)
    # Sigma=d*(xi_x-zeta_x) from the displaced density steps at x=L.
    # R_zz=-Box(h_zz)/2 implies [d_x h_zz]=-Sigma. h_zz=2*e_zz.
    sigma=S*(2*m*(xx*q+xy*ell)+la*(xx+yy+zz)*q-d*cf*q*F)/omega**2
    return np.array([C*(xx+la/(2*m)*(xx+yy+zz)),1j*S*xy,C*F,
                     (-q*S-1j*impedance*p*C)*zz-.5*sigma])


def mode(seed,ell,law=MIXTURE,impedance=1.,length=L):
    def target(z):
        val=np.linalg.det(matrix(z[0]+1j*z[1],ell,law,impedance,length))
        return val.real,val.imag
    sol=root(target,[seed.real,seed.imag],tol=1e-11)
    return complex(*sol.x),np.linalg.norm(sol.fun)


def winding(w,ell,law=MIXTURE,length=L):
    """Numerical argument-principle check within the upper half plane."""
    radius=0.4*w.imag
    assert radius>0
    for n in (48,192):
        z=w+radius*np.exp(2j*np.pi*np.arange(n)/n)
        path=np.array([np.linalg.det(matrix(v,ell,law,length=length)) for v in z])
        steps=np.angle(np.roll(path,-1)/path)
        assert abs(steps).max()<.35
        assert abs(sum(steps)/(2*np.pi)-1)<1e-6
    return radius


def check_mode(w,ell,law=MIXTURE,length=L):
    la,cf=law.la,law.cf
    k2,q,xx,yy,zz,xy,F=basis(w,ell,law)
    bd=matrix(w,ell,law,length=length)
    _,s,Vh=np.linalg.svd(bd)
    coefs=Vh[-1,:].conj()
    T=np.diag([-1,1,1,1])
    I=np.eye(3)
    biggest=[0.]
    def check(val):
        biggest[0]=max(biggest[0],np.max(abs(val)))
    fields=[]
    for j in range(4):
        k=np.array([q[j],ell,0])
        u=np.array([[xx[j],xy[j],0],[xy[j],yy[j],0],[0,0,zz[j]]])
        xi=-1j*(2*m*u@k+la*u.trace()*k)/(d*w*w)
        zeta=-1j*cf*k*F[j]/w**2
        h=2*u-1j*(np.outer(k,xi)+np.outer(xi,k))
        check(.5*h.trace()+1j*k@zeta-F[j])
        if law==ONE_SCALAR:
            # T=t+pi. Linearized Box_g T=0 and potential flow v=-grad(pi).
            pi=F[j]/(1j*w)
            check((w*w-k2[j])*pi+.5j*w*h.trace())
            check(-1j*w*zeta+1j*k*pi)
        # Direct 4D linearized Einstein tensor, with covariant wave vector (-w,k).
        K4=np.r_[-w,k]
        h4=np.zeros((4,4),complex)
        h4[1:,1:]=h
        t4=np.zeros_like(h4)
        t4[0,0]=d*(F[j]-u.trace())
        t4[0,1:]=t4[1:,0]=1j*w*d*(xi-zeta)
        t4[1:,1:]=-2*m*u+I*(cf*d*F[j]-la*u.trace())
        HK=h4@T@K4
        ric=.5*((K4@T@K4)*h4+np.outer(K4,K4)*h.trace()-np.outer(HK,K4)-np.outer(K4,HK))
        check(ric-.5*np.trace(T@ric)*T-t4)
        fields.append((h,xi,zeta))
    interior=np.zeros((3,3),complex)
    deriv=np.zeros_like(interior)
    jump=0j
    reflect=np.diag([-1,1,1])
    for j,(h,xi,ze) in enumerate(fields):
        term_p=.5*coefs[j]*np.exp(1j*q[j]*length)
        term_m=.5*coefs[j]*np.exp(-1j*q[j]*length)
        interior+=term_p*h+term_m*(reflect@h@reflect)
        deriv+=1j*q[j]*(term_p*h-term_m*(reflect@h@reflect))
        jump+=(term_p-term_m)*d*(xi[0]-ze[0])
    p=np.sqrt(w*w-ell**2+0j)
    assert p.real>0 and (p.imag>0 or ell==0.)
    e=np.array([-ell,p,0.])/w
    ext=interior[2,2]*(np.diag([0.,0.,1.])-np.outer(e,e))
    check(bd@coefs)
    check(interior[1:,1:]-ext[1:,1:])
    diff=1j*p*ext-deriv
    # Independent junction test in a continuous chart. Two synchronous patches
    # allow a normal displacement of their coordinate surfaces. Match h_xa first.
    # a,b=(t,y,z); a tangential coordinate shift at the surface is unnecessary.
    kt=np.array([-w,ell,0.])
    hxa=np.r_[0.,ext[0,1:]-interior[0,1:]]
    dshift=-jump/(2*w*w)
    slopes=-hxa-1j*kt*dshift
    dab=np.zeros((3,3),complex)
    dab[1:,1:]=diff[1:,1:]
    dab+=1j*(np.outer(kt,slopes)+np.outer(slopes,kt))
    # Singular part of G_ab from the jump in extrinsic curvature.
    eta=np.diag([-1.,1.,1.])
    surface_G=-.5*(dab-eta*np.trace(eta@dab))
    check(surface_G-np.diag([jump,0.,0.]))
    check(diff[2,2]+jump)
    assert min(abs(k2))>.01 and min(abs(q))>.01
    assert np.min(np.abs(np.diff(np.sort_complex(k2))))>.01
    assert s[-2]>1.e-5 and s[-1]<1.e-10 and biggest[0]<1.e-9
    if ell==0.:
        # A normally propagating scalar standing wave has no vacuum TT signal.
        assert abs(ext[2,2])<1.e-10 and abs(jump)>1.e-5
    else:
        assert abs(ext[2,2])>1.e-6
    return float(s[-1]),float(biggest[0]),float(abs(ext[2,2]))


def outgoing_branch(verbose=True):
    # Hold the slab fixed and open its vacuum radiation channel continuously.
    seed=6.084234+.00015j
    samples=[]
    for eta in (1.,.75,.5,.25,.125,.0625,0.):
        w,e=mode(seed,2.,ONE_SCALAR,eta)
        assert e<1.e-9 and abs(w-seed)<.0002
        assert w.imag>0 if eta else abs(w.imag)<1.e-12
        if eta:
            assert abs(np.linalg.det(matrix(w.conjugate(),2.,ONE_SCALAR,-eta)))<1.e-9
        if verbose:
            print('impedance, omega:',eta,w)
        samples.append((eta,w.real,w.imag))
        seed=w
    return np.array(samples[::-1])


if __name__=='__main__':
    for law in (Law(LAME,.5),MIXTURE,ONE_SCALAR):
        print('bulk squared frequencies at k^2=4',law,np.linalg.eigvals(scalar(4.,law)))
    for law,seeds in [(MIXTURE,[(4.612,1.),(5.495,1.),(5.771,2.)]),
                      (ONE_SCALAR,[(6.0842,2.),(6.5886,1.),(7.8896,1.)])]:
        # q=3, cos(q*L)=0. Positive frequency from the homogeneous dispersion.
        normal=np.sqrt(max(np.linalg.eigvals(scalar(9.,law))))
        print('normal incidence',law,normal,check_mode(normal,0.,law))
        for seed,ell in seeds:
            w,e=mode(seed+1.e-5j,ell,law)
            assert e<1e-9
            print('ell, omega, winding circle radius, (min singular value, residual, vacuum amplitude)',
                  ell,w,winding(w,ell,law),check_mode(w,ell,law))
    outgoing_branch()
