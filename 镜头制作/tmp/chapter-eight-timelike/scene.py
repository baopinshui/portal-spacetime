"""Free flight with Q=c S_release (tau - tau_release), time measured on the camera."""
from math import *
import numpy as np
from pathlib import Path
import json
here=Path(__file__).resolve().parent
start,end=132494,133167
N=end-start
switch=70
slow=4_000_000_000
last=json.loads((here.parent/'chapter-eight-clock-boost'/'poses.json').read_text('utf8'))[-1]
c=last['c']
S0=last['scale']
K=log(2)/(2*pi)
x0,y0,h=last['eye']
phi=atan2(y0,x0)
time0=last['time']+S0*(switch+1)/60
def ease(k,a,b):
    t=min(1.,max(0.,(k-a)/(b-a)))
    return t**3*(10+t*(-15+6*t))
def rate(x,y):
    # d log gamma = d log S, and no azimuth seam on this trajectory
    return exp(-K*(atan2(y,x)-phi))
def rhs(state):
    x,y,bx,by,a,L=state
    g=rate(x,y)
    m=g*g
    f=K/(x*x+y*y)
    return np.array([m*bx,m*by,f*y,-f*x,m*f*(x*bx+y*by)/(1+g),m])
def step(p,dt):
    dq=dt*c*S0/(slow*60)
    a=rhs(p)
    b=rhs(p+(.5*dq)*a)
    d=rhs(p+(.5*dq)*b)
    e=rhs(p+dq*d)
    return p+(dq/6)*(a+2*(b+d)+e)
states=[np.array([x0,y0,0.,0.,0.,0.])]
for i in range(N-switch-1):states.append(step(states[-1],1))
def pose(k):
    if k<switch:return dict(last,time=last['time']+S0*(k+1)/60)
    j=int(k-switch)
    x,y,bx,by,a,L=step(states[j],k-switch-j)
    g=rate(x,y)
    yaw=phi+a
    sn,cs=sin(yaw),cos(yaw)
    return dict(last,eye=[x,y,h],p=[bx*g,by*g,0.],scale=S0*g,time=time0+L/c,
                basis=[-sn,cs,0.,0.,0.,1.,-cs,-sn,0.])
def shutter(k):
    if k in (switch,N-1):return [pose(k)]
    span,n=(.097,5) if k<switch else (.36,3)
    return [pose(k+span*((i+.5)/n-.5)) for i in range(n)]
if __name__=='__main__':
    poses=[pose(k) for k in range(N)]
    (here/'poses.json').write_text(json.dumps(poses,separators=(',',':')),'utf8')
    (here/'samples.json').write_text(json.dumps([shutter(k) for k in range(N)],separators=(',',':')),'utf8')
    for k in [0,70,200,330,445,565,672]:
        p=poses[k]
        print(k,p['eye'],p['p'],p['scale'],p['time'])
