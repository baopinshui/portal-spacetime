"""Axial timelike geodesic in the v3.3 normal-acceleration metric.
T in exterior: lower clock. Internal time: paired centre clock.
ctcoord is c times the corresponding time. proper in camera seconds.
"""
import math
from math import sqrt,log,ceil
import numpy as np
from dataclasses import dataclass
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
A=25/2.45
B=1+8/A
a=.3; c=5.
lower=A+a
upper=A*B-a
fps=60
def N(s):
    x=(s+a)/(2*a)
    w=x**3*(10+x*(-15+6*x))
    return 1.-s*((1.-w)/A+w/(A+8))
xg,wg=np.polynomial.legendre.leggauss(20)
def throat(E,s=a):
    half=(s+a)*.5
    n=N(half*(1+xg)-a)
    p=np.sqrt((E-n)*(E+n))
    return half*float(wg@(n/p))/c,half*float(wg@(E/(p*n)))
def exterior(k,r0,r1):
    v0=sqrt((k-r0)*(k+r0));v1=sqrt((k-r1)*(k+r1))
    diff=(r0-r1)*(r0+r1)/(v1+v0)
    return diff/c,A*log((k+v1)/(k+v0)*r0/r1)
@dataclass
class State:
    proper:float
    n:int
    chart:int
    pos:float
    ctcoord:float
    gamma:float
    p:float
    def label(self):return 'front' if self.chart else 'exterior'
class Flight:
    def __init__(self):
        self.passes=[]
        t=u=0.
        for n in range(128):
            r0=(A+4.) if n==0 else upper
            k=(A+4.)*B**n
            d,h=exterior(k,r0,lower)
            m,l=throat(k/A)
            self.passes.append((u,t,r0,k,u+d,t+h,u+d+m,(t+h+l)/B))
            u=math.fsum([u,d,m])
            t=(t+h+l)/B
        self.limit=u
        self.end=self.limit
        self.count=ceil(fps*self.end)
        self.b_light=(A*log(upper/lower)+a*float(wg@(1/N(xg*a))))/(B-1)
    def get(self,u):
        if u<0 or u>=self.limit:raise ValueError('outside timelike geodesic')
        for n,(start,t,r0,k,enter,th,leave,tex) in enumerate(self.passes):
            if u>=leave:continue
            if u<enter:
                p0=sqrt((k-r0)*(k+r0));delta=c*(u-start)
                p=p0+delta
                r=sqrt(r0*r0-delta*(2*p0+delta))
                ct=t+A*log((k+p)/(k+p0)*r0/r)
                return State(u,n,0,r-(A+3.18),ct,k/r,p/r)
            E=k/A
            # Inverse of the monotone proper-time integral via a Chebyshev map.
            from numpy.polynomial.chebyshev import chebfit,chebval
            xs=np.cos(np.arange(21)*np.pi/20)
            us=np.array([throat(E,a*x)[0] for x in xs])
            coeff=chebfit(2*us/us[0]-1,a*xs,20)
            s=chebval(2*(u-enter)/us[0]-1,coeff)
            du,dt=throat(E,s)
            assert abs(enter+du-u)<1e-12
            g=E/N(s)
            return State(u,n,1,float(s),th+dt,float(g),float(sqrt(g*g-1.)))
        raise ArithmeticError
flight=Flight()
if __name__=='__main__':
    print('proper end',flight.limit,'light at top',flight.b_light/c,'count',flight.count)
    for i in range(0,28):
        s,t,r,k,u,v,w,x=flight.passes[i]
        if i<10 or i in (12,15,20,25):
            print(i,'entry/exit',round(u,8),round(w,8),'Ttop',round(x/c,9),'horizon margin',round((flight.b_light-x)/c,10))
    print('last',flight.get((flight.count-1)/fps))
    for i in range(flight.count):
        st=flight.get(i/fps)
        assert abs((st.gamma*st.gamma-st.p*st.p)-1)<1e-6

