from pathlib import Path
import json,sys,math,time
from math import pi,sin,cos,atan,atan2,exp,tan,log
import numpy as np
from scipy.interpolate import CubicSpline
from PIL import Image
p=Path(__file__).resolve().parent;root=p.parents[1];prior=p.parent/'chapter-eight-zoom-chain'
scene=json.loads((prior/'next.json').read_text('utf8'))
cam=scene['camera'];C=scene['settings']['lightSpeed']
first=140210;cuts=[0,324,523,775,1040];N=cuts[-1]
A,B=[np.array(m['center']) for m in scene['mouths']]
v=(B[0]-A[0])/5.4
def ease(x,a=0,b=1):
 t=min(1.,max(0.,(x-a)/(b-a)))
 return t**3*(10+t*(-15+6*t))
def ramp(t,d):
 if t<=0:return 0.
 if t>=d:return t-.5*d
 u=t/d
 return d*u**4*(2.5+u*(-3+u))
def distance(k):
 t=k/60
 return v*(max(t,0.)-ramp(t-10.35,.9)) if t<11.25 else 10.76
def bpos(k):return B-np.array([distance(k),0.,0.])
def mix(a,b,t):return a+(b-a)*t
start=np.array(cam['state']['q'])
h0=atan2(-cam['forward'][0],-cam['forward'][2])
d0=math.asin(-cam['forward'][1])
orbit=568
radius=3.37
height=.96
phase=.23
span=N-1-orbit
def angle(k):
 d=74
 t=k-orbit
 return phase+2*pi*(ramp(t,d)-ramp(t-span+d,d))/(span-d)
def around(k):
 u=angle(k)
 return bpos(k)+[radius*cos(u),height,radius*sin(u)]
data=np.array([[0,*start],[27,-1.745,.191,1.72],[66,-1.54,.43,2.96],[112,-1.07,.86,5.47],[156,-.65,1.06,6.55],[220,.48,1.13,6.38],[283,1.44,1.,5.25],[338,1.66,.92,4.28],[398,.89,.76,3.00],[462,-.86,.64,1.87],[504,-2.06,.69,1.38],[543,-2.89,.88,1.11],[orbit,*around(orbit)]])
path=CubicSpline(data[:,0],data[:,1:],axis=0,bc_type=((1,[0,0,0]),(1,[-v/60,0,0])))
def lens(f):return log(tan(f*pi/360))
def view(k,eye,h,d,fov):
 right=[cos(h),0,-sin(h)]
 up=[-sin(h)*sin(d),cos(d),-cos(h)*sin(d)]
 fw=[-sin(h)*cos(d),-sin(d),-cos(h)*cos(d)]
 inc=(k+1)*C/60
 camera={**cam,'state':{**cam['state'],'q':eye.tolist()},'forward':fw,'up':up,'E':[[0,*u] for u in (right,up,fw)],'coordinateTime':cam['coordinateTime']+inc,'properTime':cam['properTime']+inc}
 return {'camera':camera,'fov':fov}
def frame(k):
 eye=path(k) if k<orbit else around(k)
 target=mix(A,(A+bpos(k))*.5,ease(k,49,131))
 target=mix(target,A,ease(k,177,290))
 target=mix(target,bpos(k),ease(k,321,475))
 target[1]=.38*ease(k,64,123)*(1-ease(k,342,417))+.18*ease(k,376,499)
 diff=eye-target
 heading=atan2(diff[0],diff[2]) if k<orbit else pi/2-angle(k)
 dip=atan2(diff[1],math.hypot(diff[0],diff[2]))
 h=mix(mix(h0,.31,ease(k,21,82)),heading,ease(k,62,125))
 d=mix(d0,dip,ease(k,33,120))
 rad=mix(lens(scene['settings']['fov']),lens(93),ease(k,0,83))
 rad=mix(rad,lens(86),ease(k,152,265))
 rad=mix(rad,lens(96),ease(k,295,462))
 rad=mix(rad,lens(88),ease(k,460,590))
 return view(k,eye,h,d,360/pi*atan(exp(rad)))
def write(job,data,w,ss=1,selected=None):
 path=p/'job.json'
 assert not path.exists() and not (p/(job+'.job')).exists()
 (p/'take.json').write_text(json.dumps(data),'utf8')
 spec=dict(id=job,frames=list(range(len(data))) if selected is None else selected,w=w,ss=ss)
 (p/'pending.json').write_text(json.dumps(spec),'utf8')
 (p/'pending.json').rename(path)
 print(job,len(spec['frames']),w,ss)
keys=[0,26,50,70,88,107,130,156,180,203,222,250,278,305,323,335,356,380,406,429,449,472,489,497,504,523,540,565,580,610,630,658,690,712,730,760,789,820,843,868,900,926,949,973,1000,1039]
def sheet(job,ids,width=352,cols=4):
 h=width*9//16
 m=Image.new('RGB',(cols*width,h*((len(ids)+cols-1)//cols)))
 for i,k in enumerate(ids):
    f=p/'frames'/job/('%04d.png'%k)
    if f.exists():
        with Image.open(f) as im:m.paste(im.resize((width,h)),(width*(i%cols),h*(i//cols)))
 m.save(p/(job+'.jpg'),quality=96)
def trial(name,ids=keys,w=640):
 write(name,[frame(k) for k in range(N)],w,selected=ids)
 for i in range(200):
    if (p/'frames'/name/('%04d.png'%ids[-1])).is_file():break
    time.sleep(.12)
 sheet(name,ids)
if __name__=='__main__':trial(sys.argv[1])
