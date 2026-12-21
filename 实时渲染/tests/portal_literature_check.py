"""Compare published radial perturbation equations and the static portal stresses.
This reproduces a linear eigenvalue, not a nonlinear evolution of either metric.
"""
from math import pi
import numpy as np
import sympy as sp
from scipy.linalg import eigh_tridiagonal


def ellis_mode(length, intervals):
    # Gonzalez, Guzman & Sarbach, 0806.0608: regular master variable, gamma_1=0.
    # x in throat radii, Dirichlet ends far into the exponentially decaying tail.
    dx=2*length/intervals
    x=np.linspace(-length,length,intervals+1)[1:-1]
    diagonal=2/dx**2-3/(1+x*x)**2
    values=eigh_tridiagonal(diagonal,np.full(len(x)-1,-1/dx**2),
                            eigvals_only=True,select="i",select_range=(0,1))
    assert values[0]<0<values[1]
    return values[0],1/np.sqrt(-values[0])


def fluid_check():
    # Bronnikov et al., 1312.6929, eqs. (7),(8),(12), choose a=1/2 and n=2.
    x=sp.symbols("x",real=True)
    r2=1+x*x
    h=x*x/(2*r2)
    drift=-h.diff(x)+2*h/(x*r2)
    potential=(12*h*x*x+3*h-3*h.diff(x)*x*r2+1)/r2**2
    assert sp.simplify(drift)==0
    assert sp.simplify(potential-(6*(x*x-sp.Rational(1,24))**2+sp.Rational(95,96))/r2**3)==0
    print("Fluid h =",h,"; drift =",sp.simplify(drift),"; U =",sp.factor(potential))


def portal_check():
    # Local orthonormal components, theta=s=0. Units: C_G / m^2.
    a=.09
    h=2*a/pi
    R=2.
    b=a-h
    r=R+b
    p=np.array([-1/(b*r),1/(h*r),1/(h*b)])
    rho=-sum(p)
    np.testing.assert_allclose(p[:2]/p[2],[-h/r,b/r])
    np.testing.assert_allclose(rho+p[2],(2*h-a)/(h*b*r))
    assert np.all(abs(rho+p)>0)
    print("P_s, P_theta, P_phi =",p,"; rho =",rho)
    print("P_s/P_phi, P_theta/P_phi =",p[:2]/p[-1],"; (rho + P_phi) =",rho+p[-1])


if __name__=='__main__':
    times=[]
    for L,N in ((12,1200),(12,2400),(12,4800),(18,7200)):
        energy,time=ellis_mode(L,N)
        times.append(time)
        print(f'L={L:2d} N={N:4d} lambda={energy:.9f} e-fold={time:.9f}')
    assert abs(times[-1]-.846)<.0005
    assert 3.95<(times[0]-times[1])/(times[1]-times[2])<4.05
    assert abs(times[-1]-times[-2])<1e-8
    fluid_check()
    portal_check()
