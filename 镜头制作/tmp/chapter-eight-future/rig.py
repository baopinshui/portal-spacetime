import math,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from math import sin,cos,atan2,atan,asin,pi,tan,exp,sqrt,acos
base=json.loads(Path('../chapter-eight-backout/next.json').read_text('utf8'))
C=base['settings']['lightSpeed']; first=137556;N=580;last=base['camera']
A,B=[np.array(m['center']) for m in base['mouths']]
O=(A+B)*.5;p0=np.array(last['state']['q']);r0=np.linalg.norm((p0-O)[[0,2]])
az0=atan2(p0[0]-O[0],p0[2]-O[2]);h0=p0[1]
theta0=atan2(-last['forward'][0],-last['forward'][2])
pitch0=asin(-last['forward'][1])
def smooth(u):
 u=max(0,min(1,u));return u**3*(10+u*(-15+6*u))
def ramp(k,width):
 if k>=width:return k-width/2
 u=k/width
 return width*u**4*(2.5-3*u+u*u)
def view(k,p,angle,pitch,fov):
 right=[cos(angle),0,-sin(angle)]
 up=[-sin(angle)*sin(pitch),cos(pitch),-cos(angle)*sin(pitch)]
 fwd=[-sin(angle)*cos(pitch),-sin(pitch),-cos(angle)*cos(pitch)]
 t=last['coordinateTime']+(k+1)*C/60.
 cam=dict(state=dict(chart=0,ruler=1,q=p.tolist()),mode='static',U=[1,0,0,0],
          E=[[0,*v] for v in [right,up,fwd]],forward=fwd,up=up,coordinateTime=t,
          properTime=last['properTime']+(k+1)*C/60.)
 if k==0:cam={**last,'coordinateTime':t,'properTime':cam['properTime']}
 return dict(fov=fov,camera=cam)
def job(name,frames,w,ss=1):
 assert not Path('job.json').exists() and not Path(name+'.job').exists()
 Path('next.job').write_text(json.dumps(dict(id=name,frames=list(frames),w=w,ss=ss)),'utf8')
 Path('next.job').rename('job.json')
def sheet(name,frames,w=448,cols=3):
 h=w*9//16
 board=Image.new('RGB',(w*cols,h*((len(frames)+cols-1)//cols)))
 for j,k in enumerate(frames):
  with Image.open('frames/'+name+'/%04d.png'%k) as im:board.paste(im.resize((w,h)),(w*(j%cols),h*(j//cols)))
 board.save(name+'.jpg',quality=94)
