from math import *
import numpy as np
Z,HALF=3.,.6
a=.3; A=25/2.45; B=1+8/A; U=A+8-a; D=A+a
x,w=np.polynomial.legendre.leggauss(48)
N=1-a*x*(1-(1-1/B)*(.5+x*(15+x*x*(-10+3*x*x))/16))/A
L=(A*log(U/D)+a*(w@(1/N)))/(B-1)
def sequence(z):
    v=A+z
    r=A*acosh(v/D)+a*(w@(1/(N*np.sqrt(1-(A*N/v)**2))))-B*L
    yield r/5
    for i in range(1,56):
        k=v*B**i
        p=lambda t:sqrt(1-(t/k)**2)
        d=A*log1p(((U-D)*(U+D)/k**2/(p(D)+p(U)))/(1+p(U)))
        m=(A*N/k)**2;y=np.sqrt(1-m)
        r+=B**i*(d+a*(w@(m/(y*(1+y)*N))))
        yield r/5
def q(z):return list(sequence(z))[-1]
if __name__=='__main__':
    print('L',L/5)
    for z in np.arange(1.5,7.4,.5): print(z,round(q(z),4),[round(q(z-d)/B-q(z+d),4) for d in [.25,.4,.44,.5,.6,.7,.8]])
