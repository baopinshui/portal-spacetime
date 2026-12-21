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
center=world(-.08,0,1.65)
omega=radians(6.0)
source=here.parent/'chapter-eight-desk-arc'
fadeout=32
def orbit(k):
    a=(k-stop)*omega/60
    v=Q[-1][:3]-center
    return center+np.array([cos(a)*v[0]-sin(a)*v[1],sin(a)*v[0]+cos(a)*v[1],v[2]])
def drive(t,e):
    u=momentum(t);p=hypot(*u)
    S=scale(t,e)
    r=e-center
    radius=hypot(*r[:2])
    tangent=atan2(r[1],r[0])+pi*.5
    h=ease(t,34,85)
    if t>=duration:
        return 1.,1.,omega*radius*np.array([cos(tangent),sin(tangent),0.])/c
    # Blend headings on the unit sphere, so the angle follows one long ease.
    a=atan2(u[1],u[0])
    az=a+h*atan2(sin(tangent-a),cos(tangent-a))
    el=atan2(u[2],hypot(*u[:2]))*(1-h)
    unit=np.array([cos(az)*cos(el),sin(az)*cos(el),sin(el)])
    speed=c*S*p/slow+omega*radius*ease(t,34,80)
    ratio=speed/(c*S*p)
    ratio=exp(log(ratio)*(1-ease(t,82,duration-.001)))
    return S,ratio,unit*(speed/(c*S*ratio))
def motion(t,q):
    S,r,p=drive(t,q[:3])
    return S*r*np.array([*p*c,hypot(1,*p)])/60
def advance(q,t,h):
    a=motion(t,q)
    b=motion(t+h*.5,q+h*.5*a)
    d=motion(t+h*.5,q+h*.5*b)
    e=motion(t+h,q+h*d)
    return q+(h/6)*(a+2*b+2*d+e)
Q=[np.r_[eye,0.]]
for i in range(duration):
    q=Q[-1]
    for sub in range(4):q=advance(q,i+sub*.25,.25)
    Q.append(q)
def brake(k):
    t=k-old
    if t>=duration:
        return dict(base,eye=orbit(k).tolist(),p=[0.,0.,0.],scale=1.,time=base['time']+Q[-1][3]+(k-stop)/60,ratio=1.,chair=False)
    q=advance(Q[int(t)],int(t),t-int(t))
    S,r,p=drive(t,q[:3])
    return dict(base,eye=q[:3].tolist(),p=p.tolist(),scale=S,time=base['time']+q[3],ratio=r,chair=False)
def pose(k):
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
def shutter(k):
    if k in (stop,N-1):return [pose(k)]
    return [pose(k+.32*((i+.5)/3-.5)) for i in range(3)]
if __name__=='__main__':
    poses=json.loads((source/'poses.json').read_text())[:cut]+[pose(k) for k in range(cut,N)]
    (here/'poses.json').write_text(json.dumps(poses,separators=(',',':')),'utf8')
    (here/'samples.json').write_text(json.dumps([[] for _ in range(cut)]+[shutter(k) for k in range(cut,N)],separators=(',',':')),'utf8')
