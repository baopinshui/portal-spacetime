"""Exterior worldlines of a point particle; instantaneous equal-proper-time identification."""
from math import acosh, log
import numpy as np
from scipy.optimize import brentq

c, g, H = 5., 1., 8.
B = 1.+g*H/c**2
scale = c/g
ell = log(B)
t_star = scale*ell/(B-1)

def lapse(z):
    return 1+g*np.asarray(z)/c**2

def t_light(z):
    return t_star+scale*np.log(B/lapse(z))

class Drop:
    def __init__(self,height,count=55):
        self.h=height
        self.E=lapse(height)*B**np.arange(count+1)
        self.theta=np.r_[0.,np.arccosh(self.E[:-1])]
        self.T=[0.]
        for n in range(count):
            self.T.append((self.T[-1]+scale*(self.theta[n+1]-self.theta[n]))/B)
        self.T=np.array(self.T)
    def t(self,n,z):
        return self.T[n]+scale*(np.arccosh(self.E[n]/lapse(z))-self.theta[n])
    def z(self,n,t):
        return (self.E[n]/np.cosh(self.theta[n]+(np.asarray(t)-self.T[n])/scale)-1)*c*c/g
    def residual(self,n,z):
        return 1000*(self.t(n,z)-t_light(z))
    def cross(self,n,m):
        z=brentq(lambda p:self.t(n,p)-self.t(m,p),0.,self.h if n==0 else H)
        return z,self.t(n,z),self.residual(n,z)

A,F=Drop(8),Drop(4)
if __name__=='__main__':
    for d in (A,F):
        for n in range(41):
            z=np.linspace(0,d.h if n==0 else H,151)
            t=d.t(n,z)
            assert abs(t[0]-B*d.T[n+1])<1e-11
            assert np.max(abs(d.z(n,t)-z))<1e-10
            assert np.all(np.diff(t)<0)
        print(d.h,'release, first arrival, return',d.t(0,d.h),d.t(0,0),d.T[1])
        print('delta (11-10) lower, upper', (d.t(11,0)-d.t(10,0))*1e3, (d.T[11]-d.T[10])*1e3)
    for pair in [(10,11),(9,15),(8,18)]:print('8m',pair,A.cross(*pair))
    print('light upper and lower',t_star,t_light(0))
    assert np.all(np.diff(F.T)>0)
    # Beyond the computed rounds the rescaled partial sum cannot reach zero.
    # f(x)=ln(1+sqrt(1-x^-2)), with f'(x)<2/x^3 at x>=2.
    n=35
    upper=F.T[n]-t_star+B*scale/((B-1)*(F.E[n]/B)**2)
    assert upper<0
    print('4m upper bound',upper)

