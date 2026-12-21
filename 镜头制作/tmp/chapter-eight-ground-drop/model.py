from pathlib import Path
import math,sys,json,time,os,subprocess as sp
from math import sin,cos,atan2,cosh,sinh,sqrt,log,acosh,pi
import numpy as np,cv2
from PIL import Image
w=Path(__file__).resolve().parent
tmp=w.parent;root=tmp.parent;media=root/'剪辑/视频'
sys.path.insert(0,str(tmp/'chapter-eight-clock-orbit'))
from release import A,B,U,D,N,L,Z,HALF,a,x as nodes,w as weights
cv2.setNumThreads(3)
cuts=[130697,130929,131193,131445,131788,132040,132292]
base=cuts[0];count=cuts[-1]-base
split=433;push=54
turn=356
C=5.; G=2.45; H=8.;rc=A+3.3;dist=9.55
delta=A*acosh(1+((A+Z-rc)**2+dist**2)/(2*rc*(A+Z)))/C
last=(L+A*log(U/D))/C
def smooth(k,f,g):
 t=max(0.,min(1.,(k-f)/(g-f)))
 return t**3*(10+t*(-15+6*t))
def timing(k):
    # Cubic Hermite interpolation of common presentation time. Camera precedes the graph by light travel.
    marks=[(0,-delta,0),(212,-delta,0),(turn,0,.00245),(748,.965,.00255),(1091,1.907,.0028),(1343,2.469,.00135),(1594,last,0.)]
    for (f,t,r),(g,u,q) in zip(marks,marks[1:]):
        if k<=g:
            b=(k-f)/(g-f)
            return t+(u-t)*b*b*(3-2*b)+(g-f)*b*(1-b)*((1-b)*r-b*q)
    return last
def camera(k):
    t=timing(k)+delta
    az=-2.015+math.radians(5.5)*(k+664-524)/60
    eye=(-8.9+dist*sin(az),.12,dist*cos(az))
    def angle(r):
        eta=t*C/A
        past=sqrt(dist**2+(rc*cosh(eta)-r)**2)-rc*sinh(eta)
        y=r*cosh(eta)-rc+past*sinh(eta) if past>0 else (r*r-rc*rc+dist*dist)/(2*rc)
        return math.degrees(atan2(y,dist))
    pitch=(angle(U)+angle(D))*.5
    # Same orientation as the preceding shot at T=0.
    pitch+= (1.65-math.degrees(atan2(U-rc,dist)+atan2(D-rc,dist))*.5)*(1-smooth(t,0.,1.5))
    return t,eye,pitch-2.55*smooth(k,420,770),103.-9*smooth(k,410,770)
def width(k):
 return 1920-round(960*smooth(k,split,split+push))
def lapse(s):
    xi=s/a
    return 1.-s*(1-(1-1/B)*(.5+xi*(15+xi*xi*(-10+3*xi*xi))/16))/A
def throat(K,s=a):
    half=(s+a)*.5
    m=lapse(half*(1+nodes)-a)
    b=np.sqrt(1-(A*m/K)**2)
    return half*(weights@(1/(m*b))),half*(weights@(m*A/(K*b)))
def paths(z,rounds):
    # time, proper length, inertial rapidity origin, energy radius at entry to an exterior leg
    start=u=0.
    for j in range(rounds):
        K=(A+z)*B**j
        r0=U if j else K
        b0=acosh(K/r0);b1=acosh(K/D)
        tin=start+A*(b1-b0)
        pu=u+(r0-D)*(r0+D)/(sqrt((K-D)*(K+D))+sqrt((K-r0)*(K+r0)))
        yield start,u,b0-start/A,K,tin,pu
        tc,pc=throat(K)
        start=(tin+tc)/B;u=pu+pc
rounds=22
layers=33
ns=48
track=np.array([list(paths(z,rounds)) for z in np.linspace(Z-HALF,Z+HALF,layers)]).transpose(1,0,2)
center=track[:,layers//2]
def tables():
    # (K sech(chi),tanh chi,u_start - p0,chi) in the inertial frame at ground T=0.
    atlas=np.empty((rounds,layers,4))
    inner=np.empty((rounds*layers,ns+1,4))
    for j in range(rounds):
        for i in range(layers):
            start,u,chi,K,tin,pu=track[j,i]
            atlas[j,i]=K/cosh(chi)-U*math.exp(L/A),math.tanh(chi)-1,u,0 if j==0 else sqrt(1-(U/K)**2)
            for m,s in enumerate(np.linspace(-a,a,ns+1)):
                h,b=throat(K,s)
                half=(s+a)*.5
                tlight=B*L-a*(weights@(1/N))+half*(weights@(1/lapse(half*(1+nodes)-a)))
                inner[j*layers+i,m]=tin+h,pu+b,K,tin+h-tlight
    return atlas.astype('f4'),inner.astype('f4')
if __name__=='__main__':
 print('camera lag',delta,'limit',last,'frames',count)
 for f in (0,212,turn,split,496,748,1091,1343,1594):print(f,timing(f),camera(f))
 print('track',center[:5,:])
 print('first fall',center[0,4]/5)
 assert np.min(np.diff([timing(k) for k in range(count)]))>=-1e-9
