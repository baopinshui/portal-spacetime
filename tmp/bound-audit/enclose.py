"""Enclose cap Jacobi transfer with ordered matrix integrals; units c=1, speed=1."""
import numpy as np

def trace_interval(J, N=65536):
    R, h, r = 2., 2.28, 1.92
    dx=np.pi/N
    sine=np.sin(np.linspace(0,np.pi,N+1))
    lo=np.minimum(sine[1:],sine[:-1])-1e-14
    hi=np.maximum(sine[1:],sine[:-1])+1e-14
    Amin=R-r*hi-1e-14
    Amax=R-r*lo+1e-14
    k0=(1-(J/Amin)**2)**.5-1e-14
    k1=(1-(J/Amax)**2)**.5+1e-14
    d0=r/k1-1e-13
    d1=r/k0+1e-13
    # The sine is nonnegative on the exact integration domain.
    e0=-k1/h+d0*J**2*np.maximum(lo,0)/(h*Amax**3)-1e-12
    e1=-k0/h+d1*J**2*hi/(h*Amin**3)+1e-12
    prods=np.stack([d0*e0,d1*e0,d0*e1,d1*e1])
    p0,p1=prods.min(axis=0),prods.max(axis=0)
    M=np.zeros((N,2,2)); E=np.zeros_like(M)
    M[:,0,1]=dx*(d0+d1)/2; M[:,1,0]=dx*(e0+e1)/2
    E[:,0,1]=dx*(d1-d0)/2; E[:,1,0]=dx*(e1-e0)/2
    M[:,0,0]=M[:,1,1]=1+dx**2*(p0+p1)/4
    E[:,0,0]=E[:,1,1]=dx**2*(p1-p0)/4
    z=dx*np.maximum(d1,np.maximum(abs(e0),abs(e1)))
    E+=(np.exp(z)*z**3/6+2e-14)[:,None,None]
    while len(M)>1:
        A,B=M[1::2],M[::2]; Ar,Br=E[1::2],E[::2]
        E=abs(A)@Br+Ar@abs(B)+Ar@Br+1e-13*(1+(abs(A)+Ar)@(abs(B)+Br))
        M=A@B
    chord=2*R*(1-(J/R)**2)**.5
    T=M[0].trace()+chord*M[0,1,0]
    err=E[0].trace()+chord*E[0,1,0]+1e-12
    return T-err,T+err

for J in [.04,.06]:
    print(J,trace_interval(J))
