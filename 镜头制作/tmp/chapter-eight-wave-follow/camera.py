from pathlib import Path
import sys,math,json,time
from math import sin,cos,pi,log,exp,log2,atan2
import numpy as np
from PIL import Image
p=Path(__file__).resolve().parent;root=p.parents[1];prior=p.parent/'chapter-eight-sync-pass'
scene=json.loads((prior/'next.json').read_text('utf8'))
cam=scene['camera']; C=scene['settings']['lightSpeed']
first=142339;cuts=[0,239,530,768,1085];N=cuts[-1];end=first+N
A,B=[np.array(m['center']) for m in scene['mouths']]
B[0]-=10.76
S=2*B-A
q0=np.array(cam['state']['q'])
oldtake=json.loads((prior/'take.json').read_text('utf8'))
t0=(769-126)/60;growth=11.95;duration=2.30
def smooth(x,a=0,b=1):
 u=min(1.,max(0.,(x-a)/(b-a)));return u**3*(10+u*(-15+6*u))
def ramp(x,d):
 if x<=0:return 0.
 if x>=d:return x-.5*d
 u=x/d
 return d*u**4*(2.5+u*(-3+u))
def mix(a,b,f):return a+(b-a)*f
def size(t):return 2/(2-smooth(t,growth,growth+duration))
def clockA(t):return 2*t-ramp(t-growth,duration)
def D(t):
 x=t*(5.4/2.1)
 if x>=5.4:return 5.38
 return (x if x<=4.45 else 4.925-ramp(5.4-x,.95))*5.38/4.925
def tower(t,off=False):
 d=0.;xs={1:A[0]}
 for j in range(1,17):
  f=2**j;d+=f*D(t/f);xs[j+1]=A[0]+d
 d=0.
 for j in range(0,-17,-1):
  f=2.**j;d+=f*D(t/f);xs[j]=A[0]-d
 rows=[]
 for j in range(-16,17):
  f=2.**j;b=t/f;r=1. if off else size(b)
  # A new flat chart is available after the two neighboring finite layers separate.
  if j>1 and D(2*b)<.135:
   rows.extend([0.,0.,0.,0.])
  else:rows.extend([xs[j],f*r,(2*b if off else clockA(b))-t,f])
 return rows
def timing(k):
 s=k/60
 a=3.6;b=15.65;u=2.4;v=2.12
 w=log2((264-t0-(N-1)/60)/14.32+1)/(b-a+(v-u)*.5)
 z=w*(ramp(s-a,u)-ramp(s-b,v))
 dz=w*(smooth(s,a,a+u)-smooth(s,b,b+v))
 return t0+s+14.32*(2**z-1),1+14.32*log(2)*2**z*dz
def rulerAt(k):
 t=timing(k)[0]
 w=smooth(k,296,384)
 # Integrate the recording rate in the unfolded chart, with a
 # continuous handover to the clock of the growing image.
 return (t/16.5)**w
proper=[cam['properTime']+C/60]
for j in range(1,N):
 proper.append(proper[-1]+C*(timing(j)[0]-timing(j-1)[0])/rulerAt(j-.5))
def frame(k):
 if k<0:return oldtake[k]
 t,rate=timing(k)
 u=rulerAt(k);lift=log2(u)
 start=smooth(k,0,142)
 # Match initial pose and angular framing; expand distance as the lens narrows.
 axis0=(.2-q0[2])/cam['forward'][2]
 look0=q0+axis0*np.array(cam['forward'])
 dist=axis0*(41.8/axis0)**start
 aim=mix(look0,S+np.array([8.22,.31,0])*u,start)
 yaw=mix(atan2(cam['forward'][0],-cam['forward'][2]),.588,start)
 pitch=mix(math.asin(-cam['forward'][1]),.093,start)
 fw=np.array([sin(yaw)*cos(pitch),-sin(pitch),-cos(yaw)*cos(pitch)])
 q=aim-dist*u*fw
 rt=np.cross(fw,[0.,1.,0.]);rt/=np.linalg.norm(rt);up=np.cross(rt,fw)
 width=mix(2*axis0*math.tan(29*pi/180),19.65,start)+2.55*smooth(k,250,395)-2.*smooth(k,919,1065)
 fov=360/pi*math.atan(.5*width/dist)
 ruler=u
 return dict(camera={**cam,'state':{**cam['state'],'q':q.tolist(),'ruler':ruler},'forward':fw.tolist(),'up':up.tolist(),'E':[[0,*e] for e in (rt,up,fw)],'coordinateTime':t*C,'properTime':proper[k]},fov=fov,rate=rate,lift=lift)
def start(name,idx,w=640,ss=1,off=False):
 tmp=p/'job.json'
 assert not tmp.exists() and not (p/(name+'.job')).exists()
 data={}
 for k in idx:
  o=frame(k);t=o['camera']['coordinateTime']/C
  data[str(k)]={**o,'rows':tower(t,off)}
 (p/(name+'.json')).write_text(json.dumps(data,separators=(',',':')),'utf8')
 (p/'pending.json').write_text(json.dumps(dict(id=name,frames=idx,w=w,ss=ss)),'utf8')
 (p/'pending.json').rename(tmp)
def pic(name,k):return p/'frames'/name/('%04d.png'%k)
def sheet(name,idx,cols=4,w=336):
 h=w*9//16
 im=Image.new('RGB',(w*cols,h*((len(idx)+cols-1)//cols)))
 for i,k in enumerate(idx):
  path=pic(name,k)
  if path.exists():
   with Image.open(path) as f:im.paste(f.resize((w,h)),(w*(i%cols),h*(i//cols)))
 im.save(p/(name+'.jpg'),quality=96)
def trial(name,idx=None,w=640,cols=4,ss=1,off=False):
 if idx is None:idx=[-642,-640,-633,-625,-612,-585,-550,-518,-455,-376,-320,-249,-192,-146,-80,-1,0,50,93,129,179,210,255,290,335,398,427,465,523,601,652,701,750,810,853,914,965,998,1042,1084]
 start(name,idx,w,ss,off)
 for m in range(1800):
  if pic(name,idx[-1]).exists():break
  if name+' error' in (p/'render.log').read_text('utf8'):raise RuntimeError(name)
  time.sleep(.12)
 sheet(name,idx,cols)
if __name__=='__main__':trial(sys.argv[1])
