"""Two-ended portal: Einstein initial constraints, null expansions and marginal surfaces.
Lengths in metres, K_ij = -1/2 L_n gamma_ij. H is the prescribed contraction [1/m].
No evolution law for stress is used. Run with Python and NumPy.
"""
import numpy as np
from numpy.polynomial import chebyshev as cheb
from numpy.polynomial.legendre import leggauss

L=np.pi/2
R=2.
a=.09
h=a/L
B=a-h
c_light=299792458.


def data(s,t,H):
    """Interior Hamiltonian density rho/C_G after conformal change, with K=H I."""
    x=s/h
    b=a-h*np.cos(x)
    bs=np.sin(x)
    bss=np.cos(x)/h
    z=np.cos(t)
    r=R+b*z
    F=1/b+z/r
    rho0=-F*bss+np.cos(x)**2*z/(b*r)
    d2=R**2+2*R*b*z+s*s
    ds=2*(s+R*bs*z)
    dtt=-2*R*b*z
    lap=2+2*R*bss*z+bs*F*ds+dtt/(b*b)+2*R*np.sin(t)**2/r
    grad2=ds*ds+4*R**2*np.sin(t)**2
    j=H**2/4
    inv=1-j*d2
    rho=inv**2*rho0-2*j*inv*lap-3*j*j*grad2+3*H**2
    return rho0,rho,d2,ds,lap,grad2


def check_data(H):
    s,t=np.meshgrid(np.linspace(-a,a,129),np.linspace(-L,L,101),indexing="ij")
    rho0,rho,d2,ds,lap,grad2=data(s,t,H)
    # At both ends the conformal geometry joins a hyperboloid with vacuum constraints.
    ends=[0,-1]
    np.testing.assert_allclose(lap[ends],6.,atol=1e-12)
    np.testing.assert_allclose(grad2[ends],4*d2[ends],atol=1e-12)
    np.testing.assert_allclose(rho[ends],0.,atol=1e-12)
    np.testing.assert_allclose(d2[ends],R*R+2*R*a*np.cos(t[ends])+a*a)
    np.testing.assert_allclose(ds[ends],2*np.sign(s[ends])*(R*np.cos(t[ends])+a))
    np.testing.assert_allclose(ds[64],0.,atol=1e-14)
    np.testing.assert_allclose(d2[:,[0,-1]],R*R+s[:,[0,-1]]**2)
    # At plate joins d_n D^2 = 2R on both sides, n pointing out of plate.
    np.testing.assert_allclose(2*R*np.sin(abs(t[:,[0,-1]])),2*R)
    # In Minkowski space use spatial areal radius p=D/(1-H^2 D^2/4).
    D=np.linspace(0.,3.,513)
    w=1/(1-(H*D/2)**2)
    p=D*w
    p_D=w**2*(1+(H*D/2)**2)
    T_p=-H*p/np.sqrt(1+(H*p)**2)
    np.testing.assert_allclose((1-T_p**2)*p_D**2,w**2,rtol=2e-14)
    return np.max(np.abs(rho-rho0))/np.max(np.abs(rho0))


def linear_rhs(t,u,v):
    z=np.cos(t)
    return B*v, (1+B*z/(R+B*z))*u/h+B*np.sin(t)*v/(R+B*z)-2*B


def rhs(t,u,v,H):
    # s=H*u, angle alpha=H*v between surface normal and +s direction.
    if H==0:
        return linear_rhs(t,u,v)
    s=H*u
    b=a-h*np.cos(s/h)
    bs=np.sin(s/h)
    z=np.cos(t)
    r=R+b*z
    w=1/(1-(H/2)**2*(R*R+2*R*b*z+s*s))
    ca=np.cos(H*v)
    sa=np.sin(H*v)
    curvature=bs*(1/b+z/r)*ca+np.sin(t)*sa/r
    normal_half_d2=(s+R*bs*z)*ca+R*np.sin(t)*sa
    return b*np.tan(H*v)/H, b*ca*(curvature/H+w*(H*normal_half_d2-2))


def cap_angle(u,H):
    # On a flat-face chart the marginal cap is an exact horosphere.
    if H==0:
        return R+0*u
    return 2*np.arctan(R*H/(2+H*H*u))/H


def matrices(n,xi):
    V=cheb.chebvander(xi,n)
    dV=V[:,:n]@cheb.chebder(np.eye(n+1),axis=0)*(2/L)
    return V,dV


def marginal(H,n=24):
    """Fixed-order Chebyshev collocation. Linearized initial solution, 3 Newton corrections."""
    xi=-np.cos(np.arange(n+1)*np.pi/n)
    t=L*(1+xi)*.5
    V,D=matrices(n,xi)
    u=np.zeros(n+1)
    v=np.zeros(n+1)
    for lam in ([0.,H,H,H] if H else [0.]):
        U,Vv=V@u,V@v
        f,g=rhs(t,U,Vv,lam)
        eps=1.e-24
        du=rhs(t,U+1j*eps,Vv,lam)
        dv=rhs(t,U,Vv+1j*eps,lam)
        fu,gu=(q.imag[:,None]/eps for q in du)
        fv,gv=(q.imag[:,None]/eps for q in dv)
        J=np.block([[D-fu*V,-fv*V],[-gu*V,D-gv*V]])
        e=np.r_[f-D@u,g-D@v]
        # v(0)=0, v(L) fixed by regular cap at the rotation axis.
        J[0]=np.r_[0*V[0],V[0]]
        e[0]=-Vv[0]
        da=cap_angle(U[-1]+1j*eps,lam).imag/eps
        J[-1]=np.r_[-da*V[-1],V[-1]]
        e[-1]=cap_angle(U[-1],lam)-Vv[-1]
        d=np.linalg.solve(J,e)
        u+=d[:n+1]
        v+=d[n+1:]
    # Independent residual between collocation nodes, including both joins.
    xx=np.linspace(-1.,1.,317)
    W,dW=matrices(n,xx)
    U,Vv=W@u,W@v
    f,g=rhs((1+xx)*L/2,U,Vv,H)
    err=max(np.max(np.abs(f-dW@u)),np.max(np.abs(g-dW@v)),
            abs(Vv[0]),abs(Vv[-1]-cap_angle(U[-1],H)))
    assert np.min(U)>0 and np.max(H*U)<a
    # On the cap s(axis)=s(r=R)+R^2/(2/H+s(r=R)).
    depth=np.array([U[0],U[-1],U[-1]+R**2/(2+H*H*U[-1])])
    return depth,err


def spacing(H,depth):
    # Length along fixed-theta or axial coordinate lines, between the two graphs.
    q,w=leggauss(20)
    s=q[:,None]*(H*depth)[None,:]
    d2=np.column_stack((R**2+2*R*(a-h*np.cos(s[:,0]/h)),0*s[:,1]+R**2,0*s[:,2]))+s*s
    return H*depth*(w@(1/(1-H**2*d2/4)))


def main():
    depth0,err=marginal(0)
    assert err<1e-10
    print('limiting s/H [m^2] at rim crown, join, axis:',depth0)
    print('H [1/m], max|delta rho|/max|rho|, separations [mm] at crown, join, axis, ODE residual')
    old=None
    for H in (1e-2,1e-3,1e-4):
        diff=check_data(H)
        depth,err=marginal(H)
        coarse,err2=marginal(H,16)
        assert err<1e-10 and err2<1e-8
        np.testing.assert_allclose(depth,coarse,rtol=1e-9)
        if old is not None:
            assert 99.8<old/diff<100.2
        old=diff
        sep=1e3*spacing(H,depth)
        print(f'{H:.2g} {diff:.9g}',sep,f'{err:.3g}')
    np.testing.assert_allclose(depth,depth0,rtol=1e-6)
    rate=(1/B+1/(R+B))/h
    dist=2e-3/rate
    print('Initial background null expansion derivative at rim crown [1/m^2]',rate)
    print('Leading sign-crossing affine length [micron] and time [fs] at H=0.001:',
          dist*1e6,dist*1e15/c_light)


if __name__=='__main__':
    main()
