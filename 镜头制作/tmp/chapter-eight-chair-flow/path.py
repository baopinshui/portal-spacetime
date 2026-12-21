from math import *
import numpy as np
from scipy.optimize import brentq
from pathlib import Path
import json
d=Path(__file__).resolve().parent
K=log(2)/(2*pi)
start=radians(247.5)
deg=pi/180
def dir2(t):return np.array([cos(t),sin(t)])
def turn(a,b):return atan2(a[0]*b[1]-a[1]*b[0],a@b)
def scale(a):return exp(-K*(a-start))
def orbit(angle,pr,az,et,en,radii):
    a=az*deg
    p=dir2(a)*pr
    v=dir2(a-angle*deg)
    legs=[]
    for i in range(2):
        r=9-radii[i]*scale(a)
        for _ in range(5):
            u=p@v;s=sqrt(u*u+r*r-p@p)-u
            b=a+turn(p,p+s*v)
            r=9-radii[i]*scale(b)
        legs.append([p,v,s,a,b,r])
        a=b;p=p+s*v;n=dir2(a)
        v=v*et-(et+en)*(v@n)*n
        v/=np.linalg.norm(v)
    goal=dir2(start)*3.23
    delta=goal-p
    legs.append([p,v,delta@v,a,a+turn(p,goal),3.23])
    err=delta@np.array([-v[1],v[0]])
    return err,legs
