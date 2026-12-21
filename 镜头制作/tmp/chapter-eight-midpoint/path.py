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
def spin(k):
 a,b=74,110;total=N-1-(a+b)/2
 s=ramp(k,a) if k<N-1-b else total-ramp(N-1-k,b)
 return 2*pi*s/total
def pose(k):
 a=spin(k);q=az0+a
 u=smooth(k/118)
 # Right handed X,Y,Z. From above, +Z towards +X is counterclockwise.
 h=h0+(.9-h0)*u
 p=O+np.array([r0*sin(q),h,r0*cos(q)])
 # Widen the lens continuously on the A side to include the raised plate and subtitle margin.
 def positive(s):return s+sqrt(s*s+.07)+.27-sqrt(.07)
 side=positive(-sin(q))/positive(1.)
 angle=q+(theta0-az0)*(1-u)
 pitch=(1-u)*pitch0+u*atan2(h-.345,r0)
 fov=base['settings']['fov']+u*3.25+24.8*side**1.16*smooth(k/68)
 right=[cos(angle),0,-sin(angle)]
 up=[-sin(angle)*sin(pitch),cos(pitch),-cos(angle)*sin(pitch)]
 fwd=[-sin(angle)*cos(pitch),-sin(pitch),-cos(angle)*cos(pitch)]
 t=last['coordinateTime']+(k+1)*C/60.
 cam=dict(state=dict(chart=0,ruler=1,q=p.tolist()),mode='static',U=[1,0,0,0],
          E=[[0,*v] for v in [right,up,fwd]],forward=fwd,up=up,coordinateTime=t,
          properTime=last['properTime']+(k+1)*C/60.)
 if k==0:cam={**last,'coordinateTime':t,'properTime':cam['properTime']}
 return dict(fov=fov,camera=cam)
def take(blur):
 frames=[pose(k) for k in range(N)]
 if blur:
  for k in range(1,N-1):
   if spin(k+.5)-spin(k-.5)>.0008:
    frames[k]['samples']=[pose(k+u) for u in [-.15,0,.15]]
 Path('take.json').write_text(json.dumps(frames,separators=(',',':')),'utf8')
 nxt={**base,'camera':frames[-1]['camera'],'settings':{**base['settings'],'fov':frames[-1]['fov']}}
 Path('next.json').write_text(json.dumps(nxt,ensure_ascii=False,indent=1),'utf8')
 return frames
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
if __name__=='__main__':
 name=sys.argv[1]
 take(name=='black')
 if name=='black':job(name,range(N),1920,2)
 else:
  keys=[0,54,100,133,156,174,193,231,276,326,359,390,404,420,437,465,492,520,545,558,568,573,577,579]
  job(name,keys,896)
  for _ in range(320):
   if Path('frames/'+name+'/0579.png').exists():break
   if name+' error' in Path('render.log').read_text('utf8'):raise RuntimeError('see render.log')
   time.sleep(.25)
  sheet(name,keys,384,4)
