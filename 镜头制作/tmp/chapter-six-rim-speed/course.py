from pathlib import Path
import json, math
import numpy as np
from scipy.optimize import brentq

w=Path(__file__).resolve().parent
old=w.parent/'chapter-six-local-choice';root=w.parents[1]
last=json.loads((old/'full/scene.json').read_text('utf8'))['samples'][-1]
cfg_source=(old/'scene.html').read_text('utf8')
anchor='const {cfg,last,specs,targets}='
payload=json.JSONDecoder().raw_decode(cfg_source.rsplit(anchor,1)[1])[0]
R=payload['cfg']['params']['R'];ctr=np.array(last['mouths'][0]['center']);aim=np.array(last['aim'])
q0=np.array(last['q']);alpha=np.arctan2(*(q0-ctr)[[0,2]])
T=last['T'];tau=last['mouths'][0]['tau'];axis=np.array(last['mouths'][0]['frame'][1][1:])
angle0=np.arctan2(*axis[[0,2]])
start=103236;end=103786
n=np.arange(end-start+1) # n=0 is previous frame
def ease(x):return np.clip(x,0,1)**3*(10+np.clip(x,0,1)*(-15+6*np.clip(x,0,1)))
def area(x): # integral of quintic ease from 0 to x
    y=np.clip(x,0,1);return y**4*(2.5+y*(-3+y))+np.maximum(x-1,0)
def eye(n):
    # Match the previous orbit's position and velocity. Ease to a slow drift for the annotation.
    th=alpha-.00155*n+.00128*100*area(n/100)
    return np.stack([ctr[0]+7.3*np.sin(th),np.zeros_like(th)+q0[1],ctr[2]+7.3*np.cos(th)],axis=-1)
def rim(t):return ctr+R*np.stack([np.sin(t),np.zeros_like(t),np.cos(t)],axis=-1)
def course(side,rate,span):
    old_angle=angle0+np.pi*(side<0)
    obs=lambda u: u+np.linalg.norm(rim(old_angle+.156*u)-q0)
    e0=brentq(obs,-11,-3)
    theta=old_angle+.156*e0
    d=(rim(theta)-q0)/np.linalg.norm(rim(theta)-q0)
    qt=np.array([-7.3*.00155*np.cos(alpha),0,7.3*.00155*np.sin(alpha)])
    vt=R*.156*np.array([np.cos(theta),0,-np.sin(theta)])
    first=(.049+d@qt)/(1+d@vt)
    tr=lambda t: tau+e0+first*t+(rate-first)*span*area(t/span)
    # Local angular velocity keys in proper seconds. At the start of “可以大于等于光速”
    # the annotated part of the mouth crosses 1c. The full value is held while the next line begins.
    keysn=np.array([0,115,224,308,375,445,565]);val=[.156,.202,.30,.433,.556,1.16,1.16]
    times=tr(keysn);now=tr(n);angles=theta+.156*(now-times[0]);omega=np.zeros(len(n))+.156
    for a,b,l,r in zip(times,times[1:],val,val[1:]):
        angles+=(r-l)*(b-a)*area((now-a)/(b-a));omega+=(r-l)*ease((now-a)/(b-a))
    Q=eye(n);E=rim(angles);ts=(now-tau)+T+np.linalg.norm(E-Q,axis=1)
    dist=np.linalg.norm(E-Q,axis=1)
    tang=R*np.stack([np.cos(angles),np.zeros_like(n),-np.sin(angles)],axis=-1)
    jac=1+((E-Q)*tang).sum(axis=1)/dist*omega
    return times,val,np.column_stack((now,angles,omega,ts,jac)),Q
if __name__=='__main__':
    options=[]
    for side in [1,-1]:
        for rate in np.arange(.006,.035,.0002):
            for span in [40,60,90,120,150]:
                _,_,m,Q=course(side,rate,span)
                dt=np.diff(m[:,3]);j=m[:,4]
                if dt.min()<.002 or j.min()<.15:continue
                options.append((round(float(min(dt[-85:])/.016+min(j)*.3-abs(dt[100]-.020)*22-abs(rate-.016)*22),3),side,round(rate,4),span,dt.min(),dt.max(),j.min(),m[-1,1]-m[0,1],dt[-1]))
    print(*sorted(options,reverse=True)[:14],sep='\n')

