import gzip
import json
import math
import sys
import xml.etree.ElementTree as E

import numpy as np
from PIL import Image
from revise import c,checks,oldcache,r,w

sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
shared=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
exec(shared[shared.index('def track_rows'):shared.index('before=w/')])
before=w/'before.prproj'
after=r.project/'传送门.prproj'
assert track_rows(before)==track_rows(after) and captions(before)==captions(after)
for k in checks:
    f=f'f{k:04}.jpg'
    pr=c/'program'/f'pr-{r.start+k}.png'
    assert abs(rgb(pr)-rgb(c/'composite'/f)).mean()<4
    if k<100:continue
    old=np.asarray(Image.open(oldcache/'composite'/f),dtype='int16')
    new=np.asarray(Image.open(c/'composite'/f),dtype='int16')
    x,y=np.rint(json.loads((c/'desk'/(f+'.json')).read_text())['where']).astype(int)
    x+=960
    old[y-115:y+115,x-115:x+115]=new[y-115:y+115,x-115:x+115]
    assert abs(old-new).mean()<.035,(k,abs(old-new).mean())

# Independently project material-space outline samples through the actual oblique shot.
# The mid-collar arc length below is high-resolution numerical quadrature independent of the shader table.
arr=np.array
unit=lambda p:p/np.linalg.norm(p)
def rot(a):
    return arr([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
def ease(k,a,b):
    t=max(0,min(1,(k-a)/(b-a)))
    return t**3*(10+t*(-15+6*t))
u=np.linspace(0,np.pi,4097)
h=.45;scale=1.125*5.76/(2*4.05*1.29)
speed=h*np.hypot(np.cos(u),.90*1.95/scale*np.sin(u))
arcs=np.r_[0,np.cumsum((speed[1:]+speed[:-1])/2*np.diff(u))]
theta=math.atan2(-1.13,.08)
deskRotation=rot(theta-.026)
flat=arr([*(1.125*(rot(theta)@arr([.65,1.]))+arr([0,2.32+np.pi*h/2])),-h-.032+1.125*.056])
def world(xy,z):
    return flat+arr([*(scale*(deskRotation@xy)),.90*(z-(1.8+.045-h))])

route=json.loads((r.old/'route.json').read_text())['frames']
for k in [320,422,506,669]:
    p=route[k];x,_,z=p['loc'];vx,vz=p['forward'];angle=p['phi']-.83
    tunnel=p['state']['chart']!=0
    angleXY=rot(angle)
    def curve(t):
        ang=np.interp(-t,arcs,u) if t<0 else 0.
        return 1-h*math.sin(ang)+max(0,t),1.8+.045-h+1.95*h*(1+math.cos(ang))
    if tunnel:
        ang=np.pi*(z+.3)/.6
        t0=-np.interp(ang,u,arcs);rad,height=curve(t0)
        centerXY=arr([x,-rad]);direction=unit(arr([vx,vz*np.interp(ang,u,speed)*np.pi/.6]))
    else:
        axis=np.clip(x,-2,2);rr=np.hypot(x-axis,z);t0=(rr-.3)*2.15
        normal=arr([x-axis,-z])/rr
        centerXY=arr([axis,0])+normal*(1+t0);height=1.8+.045-h+1.95*h*2
        v=arr([vx,-vz]);vr=v@normal
        direction=unit((v-normal*vr)*(1+t0)/rr+2.15*normal*vr)
    position=world(angleXY@centerXY,height);aim=world(arr([0,0]),.045+1.8+h*.52)
    escape=ease(k,556,669);dist=11.4*1.125*(.54+.065*escape)
    target=aim+(position-aim)*(.46+.16*escape);target[2]=aim[2]+.25*(position[2]-aim[2])+.08
    hor=rot(theta)@arr([math.sin(.08),-math.cos(.08)])
    eye=target+dist*arr([*(hor*math.cos(math.pi/6)),.5])
    fw=unit(target-eye);rt=unit(np.cross(fw,[0,0,1]));up=np.cross(rt,fw)
    def project(worldPoint):
        v=worldPoint-eye
        return arr([1440,540])+540/math.tan(math.radians(18.5))/(v@fw)*arr([v@rt,-v@up])
    def sample(side,forward):
        delta=1.40*(direction*forward+arr([-direction[1],direction[0]])*side)
        if not tunnel:return project(world(angleXY@(centerXY+delta),height))
        rr,zz=curve(t0-delta[1])
        return project(world(angleXY@arr([x+delta[0],-rr]),zz))
    im=np.asarray(Image.open(c/'program'/f'pr-{r.start+k}.png').convert('RGB'))
    for side,forward in [(0,0),(-.184,.169),(.184,.169),(0,.169)]:
        xx,yy=np.rint(sample(side,forward)).astype(int)
        ink=im[yy-4:yy+5,xx-4:xx+5,:].max(2).min()
        assert ink<135,(k,side,forward,xx,yy,ink)
print('Verified',len(checks),'Premiere frames, plus projected outline points on collar and paper.')
