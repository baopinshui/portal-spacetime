"""Axial paper section of the fixed 2:1 pair. Positive page ordinate is down."""
from pathlib import Path
import os,sys,json,math
from functools import lru_cache
import numpy as np
from scipy.interpolate import PchipInterpolator
w=Path(__file__).resolve().parent
root=w.parents[1]
previous=w.parent/'chapter-eight-future'
scene=json.loads((previous/'next.json').read_text('utf8'))
a,b=scene['mouths']
D=b['center'][0]-a['center'][0]
R=scene['params']['R']
K=b['weylScale']/a['weylScale']
assert K==.5 and abs(D-5.38)<1e-7
first=138965
edges=[0,229,569,745,1007]
last=first+edges[-1]
def captions_now():
    here=Path.cwd()
    os.chdir(root)
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    try:
        from captions import captions
        data=captions(root/'剪辑/传送门.prproj')
    finally:os.chdir(here)
    lines=[(a-first,b-first,t) for a,b,t in data if first<=a<last]
    assert [(a,b) for a,b,t in lines]==list(zip(edges,edges[1:])),lines
    assert lines[0][2]=='在空间上，这大致符合optozorax的结论，'
    return lines
def fade(k,a,b):
    u=max(0,min(1,(k-a)/(b-a)))
    return u**3*(10+u*(6*u-15))
def mix(x,y,t):return x+(y-x)*t
# A meridional ray through the last camera position. Draw its receiver
# farther along that same free segment to give its arrow enough room.
slope=1/16
theta=math.atan(slope)
cam=np.array(scene['camera']['state']['q'])-a['center']
y0=-np.linalg.norm(cam[1:])-slope*cam[0]
yfix=-slope*D/(1-K)
def height(n):return yfix+(y0-yfix)*K**n
def point(n,u):return np.array([D*u,height(n)+D*slope*u])
receive=.755
N=5
# Continuous distance, in units of one free segment. The photon travels
# toward increasing q. Running q backward traces the same geodesic.
qlo=.5-N
r0=76
r1=548
follow=629
arrive=953
back=PchipInterpolator([r0,196,284,362,431,495,r1],[receive,0,-1,-2,-3,-4,qlo])
def ramp(t,d):
    if t<=0:return 0
    if t>=d:return t-.5*d
    u=t/d
    return d*u**4*(2.5+u*(-3+u))
def position(k):
    if k<r0:return receive
    if k<r1:return float(back(k)) if k<495 else -4-.5*(1-((r1-k)/(r1-495))**1.78)
    if k<=follow:return qlo
    if k>=arrive:return receive
    t=k-follow
    dt=arrive-follow
    return qlo+(receive-qlo)*(ramp(t,24)-ramp(t-dt+28,28))/(dt-26)
def lap(q):return -math.floor(q)
def u_of(q):return q-math.floor(q)
def pop(k):return fade(k,14,43)*(1-fade(k,957,990))
def blur(k):return fade(k,0,42)*(1-fade(k,961,1006))
def hud(k):return 1-fade(k,0,14)+fade(k,990,1006)
def test():
    print(captions_now())
    assert abs(point(0,cam[0]/D)[1]+np.linalg.norm(cam[1:]))<1e-10
    assert abs(yfix)<R and abs(height(0))<R
    for n in range(0,35):
        assert abs(point(n+1,1)[1]-K*point(n,0)[1])<1e-12
        assert abs(point(n+1,1)[1])<K*R
        assert abs(height(n+1)-yfix)<=abs(height(n)-yfix)
    print('heights A',*[round(height(n),4) for n in range(7)],'limit',yfix)
    q=np.array([position(i) for i in range(edges[-1])])
    assert (np.diff(q[:r1+1])<=0).all() and (np.diff(q[r1:])>=0).all()
    print('reverse',np.where(np.diff(np.floor(q))<0)[0]+1,'forward',np.where(np.diff(np.floor(q))>0)[0]+1)
    for n in range(N,0,-1):
        p=np.array([1,math.cos(theta),math.sin(theta),0])*2**n
        assert np.isclose(np.dot(p[1:],p[1:]),p[0]**2)
        assert p[0]*K==2**(n-1)
    print('remaining error after 5 cycles',abs(height(N)-yfix))
if __name__=='__main__':test()
