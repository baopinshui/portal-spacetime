"""Clockwise camera track in the closed Weyl room. k=0 is sequence frame 131578."""
from pathlib import Path
from math import exp, log, pi, sin, cos, radians, degrees, atan2, hypot
import json
from functools import lru_cache

here = Path(__file__).resolve().parent
previous = here.parent / 'chapter-eight-spacelike'
last = json.loads((previous/'poses.json').read_text('utf8'))[-1]
start, split, end = 131578, 132042, 132494
N = end-start
switch = 45
r0 = hypot(*last['eye'][:2])
a0 = atan2(last['eye'][1],last['eye'][0])
dy0 = atan2(last['basis'][7],last['basis'][6]) - a0 - pi
K = log(2)/(2*pi)

def ease(k,a,b):
    if k<=a: return 0.
    if k>=b: return 1.
    x=(k-a)/(b-a)
    return x**3*(10+x*(-15+6*x))

def swept(k,a,b):
    # Exact time integral of the quintic speed ramp, in observer seconds.
    if k<=a: return 0.
    if k>=b: return (k-.5*(a+b))/60
    x=(k-a)/(b-a)
    return (b-a)/60*x**4*(2.5+x*(-3+x))

def arc(k,v):
    return (33*swept(k,0,96)+51*swept(k,29,120)+(v-84)*swept(k,326,515)
            +(6-v)*swept(k,637,792)-6*swept(k,759,915))

# Arrive face-on to the zero degree clock, with no change of angular direction.
last_angle = 1440+degrees(a0)
vmax = (last_angle-arc(915,0))/(arc(915,1)-arc(915,0))

def bearing(k):
    return radians(arc(k,vmax))

def scale(k):
    return last['scale']*exp(K*bearing(k))

def elapsed(a,b):
    # Two-point Gauss quadrature is exact to roundoff at this frame rate.
    h=(b-a)*.5
    m=(b+a)*.5
    z=h/3**.5
    return h*(scale(m-z)+scale(m+z))/60

@lru_cache(None)
def table():
    clocks=[last['time']+last['scale']/60]
    for k in range(N-1):
        clocks.append(clocks[-1]+elapsed(k,k+1))
    return clocks

def pose(k):
    i=int(k)
    time=table()[i]+elapsed(i,k)
    a=a0-bearing(k)
    # During the change of causal type the ray's initial time component
    # grows from 0 to -1. Its spatial deflection vanishes with 1-t^2.
    t=-ease(k,0,switch)
    yaw=a+pi+dy0*(1-t*t)
    r=r0-.88*ease(k,72,535)-2.18*ease(k,546,743)-2.36*ease(k,651,881)
    z=last['eye'][2]-.8*ease(k,562,802)
    return dict(eye=[r*cos(a),r*sin(a),z],
        basis=[sin(yaw),-cos(yaw),0, 0,0,1, cos(yaw),sin(yaw),0],
        hfov=last['hfov'],p=[0,0,0],scale=scale(k),time=time,chair=last['chair'],
        c=last['c'],spacelike=k<switch,restTime=t,shift=k>=switch,
        clockShift=True,tintWeight=ease(k,switch,switch+18),quality=last['quality'])

def shutter(k):
    # Do not integrate across the cut or switch between two ray modes within a frame.
    if k in (0,switch,N-1):return [pose(k)]
    n=3 if k<56 else 5 if k<385 or k>=739 else 9
    span=.30-.203*ease(k,665,820)
    return [pose(k+span*((i+.5)/n-.5)) for i in range(n)]

if __name__=='__main__':
    poses=[pose(k) for k in range(N)]
    (here/'poses.json').write_text(json.dumps(poses,separators=(',',':')),'utf8')
    (here/'samples.json').write_text(json.dumps([shutter(k) for k in range(N)],separators=(',',':')),'utf8')
    print('vmax',vmax,'sweep',last_angle,'first deflection',degrees(dy0))
    for k in sorted(set([0,45,63,277,463,728,915]+list(range(90,N,60)))):
        p=poses[k]
        print(k,'bearing, rate, R, z, scale, room clock',*(round(x,4) for x in [
            degrees(a0-bearing(k))%360,degrees(bearing(k+.5)-bearing(k-.5))*60,hypot(*p['eye'][:2]),
            p['eye'][2],p['scale'],p['time']]))
