"""Free flight with Q=c S_release (tau - tau_release), time measured on the camera."""
from math import *
import numpy as np
from pathlib import Path
import json
here=Path(__file__).resolve().parent
start,end=132494,133353
N=end-start
switch=70
slow=1./1.8e-10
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
def free(k):
    if k<switch:return dict(last,time=last['time']+S0*(k+1)/60)
    j=int(k-switch)
    x,y,bx,by,a,L=step(states[j],k-switch-j)
    g=rate(x,y)
    yaw=phi+a
    sn,cs=sin(yaw),cos(yaw)
    return dict(last,eye=[x,y,h],p=[bx*g,by*g,0.],scale=S0*g,time=time0+L/c,
                basis=[-sn,cs,0.,0.,0.,1.,-cs,-sn,0.])
from layout import world,axes,local
from functools import lru_cache
from scipy.interpolate import CubicSpline
cut=133167-start
old=cut-1
stop=cut+93
duration=stop-old
base=free(old)
eye=np.array(base['eye'])
p0=np.array(base['p'])
a0=atan2(eye[1],eye[0])
Sbase=base['scale']
# Keep the initial tangent, allowing the previous Weyl acceleration to trail off smoothly.
p1=np.array(free(old+.5)['p'])-np.array(free(old-.5)['p'])
from layout import X,Y,Z
def momentum(t):
    f=1-ease(t,0,duration)
    v=p0+p1*t*exp(-t/5)
    yaw=atan2(v@Y,v@X)-radians(74)*ease(t,0,49)
    pitch=-radians(29)*ease(t,0,42)
    return np.linalg.norm(v)*f*(cos(pitch)*(X*cos(yaw)+Y*sin(yaw))+sin(pitch)*Z)
def scale(t,x):
    a=atan2(x[1],x[0])
    # Recalibrate the observer's own scale, leaving the room and chair untouched.
    return exp((log(Sbase)-K*(a-a0))*(1-ease(t,23,duration))**2)
def motion(t,q):
    p=momentum(t)
    return scale(t,q)*np.array([*p,hypot(1,*p)])*c/(60*slow)
def advance(q,t,h):
    a=motion(t,q)
    b=motion(t+h*.5,q+h*.5*a)
    d=motion(t+h*.5,q+h*.5*b)
    e=motion(t+h,q+h*d)
    return q+(h/6)*(a+2*b+2*d+e)
Q=[np.r_[eye,0.]]
for i in range(duration):Q.append(advance(Q[-1],i,1.))
center=world(-.08,0,1.65)
omega=radians(6.0)
def orbit(k):
    u=k-stop
    ramp=10.
    if u<ramp:
        h=u/ramp
        t=ramp*h**3*(1-.5*h)
    else:t=u-.5*ramp
    a=omega*t/60
    v=Q[-1][:3]-center
    return center+np.array([cos(a)*v[0]-sin(a)*v[1],sin(a)*v[0]+cos(a)*v[1],v[2]])
def brake(k):
    t=k-old
    if k>=stop:
        return dict(base,eye=orbit(k).tolist(),p=[0.,0.,0.],scale=1.,time=base['time']+Q[-1][3]/c+(k-stop)/60)
    q=advance(Q[int(t)],int(t),t-int(t))
    return dict(base,eye=q[:3].tolist(),p=momentum(t).tolist(),scale=scale(t,q),time=base['time']+q[3]/c)
def raw_pose(k):
    m=free(k) if k<=old else brake(k)
    if k<=433:return m
    e=np.array(m['eye']);p=np.array(m['p'])
    t=world(-.08,0.,1.65)-e
    t/=np.linalg.norm(t)
    n=t+p*(1+np.dot(t,p)/(1+hypot(1,*p)))
    y=atan2(n[1],n[0])%(2*pi);pitch=atan2(n[2],hypot(*n[:2]))
    b=m['basis'];startyaw=atan2(b[7],b[6])%(2*pi)
    turn=ease(k,455,stop)
    tilt=ease(k,470,stop)
    return dict(m,basis=axes(startyaw+turn*(y-startyaw),pitch*tilt),
                hfov=119.-53*ease(k,520,stop))
# Ease the look direction through the change to the orbital camera.
# Keep the speed continuous where the cinematic dolly takes over.
def yaw_at(k):
    b=raw_pose(k)['basis']
    return atan2(b[7],b[6])
a,b=750,780
ya,yb=yaw_at(a),yaw_at(b)
da,db=[(yaw_at(i+.001)-yaw_at(i-.001))/.002 for i in (a,b)]
def pose(k):
    m=raw_pose(k)
    if a<k<b:
        t=(k-a)/(b-a)
        y=ya+(yb-ya)*t*t*(3-2*t)+(b-a)*t*(1-t)*((1-t)*da-t*db)
        m['basis']=axes(y,asin(m['basis'][8]))
    return m
def shutter(k):
    if k in (switch,stop,N-1):return [pose(k)]
    span,n=(.097,5) if k<switch else (.32,3)
    return [pose(k+span*((i+.5)/n-.5)) for i in range(n)]
if __name__=='__main__':
    poses=json.loads((here.parent/'chapter-eight-desk-stop'/'poses.json').read_text())[:cut]+[pose(k) for k in range(cut,N)]
    (here/'poses.json').write_text(json.dumps(poses,separators=(',',':')),'utf8')
    (here/'samples.json').write_text(json.dumps([[] for _ in range(cut)]+[shutter(k) for k in range(cut,N)],separators=(',',':')),'utf8')
    for k in [672,690,701,712,730,750,766,794,825,858]:
        m=poses[k]
        print(k,local(m['eye']).round(4),round(m['scale'],3),round(hypot(*m['p'])/hypot(1,*m['p']),4),round(degrees(atan2(m['basis'][7],m['basis'][6]))%360,2),round(degrees(asin(m['basis'][8])),2),round(m['hfov'],1))
