from pathlib import Path
import json,sys,time,math
from math import pi,sin,cos,atan,atan2,tan,exp,log
import numpy as np
from scipy.interpolate import CubicSpline
from PIL import Image
p=Path(__file__).resolve().parent;root=p.parents[1];prior=p.parent/'chapter-eight-wave-follow';sync=p.parent/'chapter-eight-sync-pass'
scene=json.loads((p/'base.json').read_text('utf8'))
cam=scene['camera'];C=scene['settings']['lightSpeed']
first=143904;cuts=[0,278,608];N=cuts[-1];end=first+N
A,B=[np.array(m['center']) for m in scene['mouths']];M=(A+B)*.5
q0=np.array(cam['state']['q'])
def smooth(k,a,b):
    x=min(1.,max(0.,(k-a)/(b-a)))
    return x**3*(10+x*(-15+6*x))
def ramp(x,d):
    if x<=0:return 0.
    if x>=d:return x-d/2
    u=x/d
    return d*u**4*(2.5+u*(-3+u))
def mix(a,b,t):return a+(b-a)*t
def progress(k):return 5.4*(k/126)
def shift(k):
    u=progress(k)
    d=ramp(min(u,10.8-u),.95)*(5.38/4.925)
    return d if k<=126 else 10.76-d
def speed(k):return 5.38/4.925*(5.4/2.1)*smooth(min(progress(k),10.8-progress(k)),0,.95)
def bpos(k):return B-np.array([shift(k),0,0])
def view(k,q,aim,fov):
    fw=aim-q;fw=fw/np.linalg.norm(fw)
    rt=np.cross(fw,[0.,1.,0.]);rt/=np.linalg.norm(rt);up=np.cross(rt,fw)
    return {'camera':{**cam,'state':{**cam['state'],'q':q.tolist()},'forward':fw.tolist(),'up':up.tolist(),'E':[[0,*e] for e in (rt,up,fw)],'coordinateTime':(k-126)*C/60,'properTime':cam['properTime']+(k+1)*C/60},'fov':fov}
def spline(data):
    x=np.array(data,float)
    return CubicSpline(x[:,0],x[:,1:],bc_type=((1,np.zeros(x.shape[1]-1)),(1,np.zeros(x.shape[1]-1))))
path=spline([[0,*q0],[26,.16,.99,6.63],[48,-.26,1.02,5.82],[71,-1.07,.92,4.27],[94,-1.87,.81,2.59],[108,-2.21,.78,1.94],[126,-2.94,.62,1.89],[151,-4.10,.67,2.21],[181,-5.51,.82,2.74],[216,-7.16,.96,3.16],[252,-8.88,1.,3.64],[315,-11.42,.98,3.81],[402,-14.12,.78,3.58],[487,-15.68,.64,3.27],[550,-15.75,.58,3.21],[633,-15.31,.51,3.31],[706,-14.72,.52,3.46],[768,-14.64,.54,3.56]])
def oldpose(k):
    q=path(k)
    aim=mix(M,(A+bpos(k))*.5,smooth(k,0,64))
    aim=mix(aim,bpos(k),smooth(k,84,162))
    aim[0]-=1.23*smooth(k,125,219)+.57*smooth(k,232,367)+1.28*smooth(k,455,630)
    aim[1]=.41-.17*smooth(k,10,102)-.04*smooth(k,163,256)
    fov=88+35*smooth(k,13,102)-19*smooth(k,150,280)-35*smooth(k,315,505)-11*smooth(k,516,660)
    return view(k,q,aim,fov)
# The entering B is the tip. At s=0 the host A pairs to an already
# stationary, full-sized B at local proper time delay.
delay=18.
sep=5.38
growth=11.95
span=2.30
lag=delay+growth+span/2
def radius(s):return 2/(2-smooth(s,growth,growth+span))
def epochA(s):return 2*s-ramp(s-growth,span)-lag
def offset(s):return shift(126+s*60)-sep
def exposure(k):
    if k<142:return -2.1,0.
    # The integral of the short ramp about the meeting is half its width.
    d=k-181.5
    t=3*d+3*(ramp(d+2.5,2)-ramp(d-.5,2)-1.5)
    v=3+3*(smooth(d,-2.5,-.5)-smooth(d,.5,2.5))
    # Make three periods in the pullback, then settle at normal speed.
    a=278;w=77;b=546;l=54
    peak=((60*60-3*(607-181.5)-4.5+2*(607-b-l/2))/(b-a+(l-w)/2))+3
    t+=(peak-3)*ramp(k-a,w)-(peak-1)*ramp(k-b,l)
    v+=(peak-3)*smooth(k,a,a+w)-(peak-1)*smooth(k,b,b+l)
    for a,b,drift in [(320,366,-.10),(384,445,.15),(470,531,-.05)]:
        u=(k-a)/(b-a)
        t+=60*drift*smooth(u,0,1)
        if 0<u<1:v+=60*drift*30*u*u*(1-u)**2/(b-a)
    return t/60,v
def cycle(t):
    n=max(0,math.floor(t/delay))
    return n,t-n*delay
def rewind(k):
    if k>=100:return 0.,0.
    rate=1854/(100-12)
    return 1854-rate*(ramp(k,12)-ramp(k-88,12)),rate*(smooth(k,0,12)-smooth(k,88,100))
def pose(k):
    t,v=exposure(k)
    f=126+t*60
    eye=oldpose(max(0,min(f,252)))
    if k<=189:return eye
    # Blend from the existing pass into a side view of the leading end,
    # then reveal the vanishing point as the camera backs away.
    # The optical axis follows the head rather than the rebased origin.
    w=smooth(k,189,263)
    pull=smooth(k,257,580)
    x=-7.92-sep*(t-4.9)/delay
    q=np.array([x-2.98-5.9*pull,1.25+3.25*pull,4.95+7.1*pull])
    aim=np.array([x+1.65+10.65*pull,.26,.20])
    fov=77-4*pull
    if w<1:
        q1=np.array(eye['camera']['state']['q'])
        if f>252:q1=q1+(f-252)*path(252,1)
        f1=np.array(eye['camera']['forward'])
        look=q1+f1*((.2-q1[2])/f1[2])
        look[0]+=.8*smooth(k,189,210)*(1-smooth(k,220,244))
        if f>252:look[0]-=(f-252)*path(252,1)[0]
        q=mix(q1,q,w);aim=mix(look,aim,w);fov=mix(eye['fov'],fov,w)
    return view(f,q,aim,fov)
def framed(k):
    f=pose(k)
    if not 174<k<248:return f
    t,v=exposure(k)
    cam=f['camera']
    q=np.array(cam['state']['q'])
    fw=np.array(cam['forward'])
    w=smooth(k,178,194)*(1-smooth(k,221,248))
    yaw=mix(atan2(fw[0],-fw[2]),math.radians(13.25+.60*(k-181)),w)
    h=math.asin(fw[1])+math.radians(6.6)*smooth(k,174,191)*(1-smooth(k,192,233))
    return view(126+t*60,q,q+np.array([sin(yaw)*cos(h),sin(h),-cos(yaw)*cos(h)]),f['fov'])
def frame(k):
    t,rate=exposure(k);n,s=cycle(t)
    eye=framed(k)
    q=eye['camera']['state']['q']
    # In the cover, x_n=A+n*sep-D(T+n*delay). Rebase on the current host.
    q[0]+=n*sep
    eye['camera']['coordinateTime']=s*C
    return {**eye,'motion':[s,float(A[0]-offset(s)),radius(s),epochA(s)],'level':n,'time':t,'rate':rate}
def pic(name,k):return p/'frames'/name/('%04d.png'%k)
def start(name,idx,w=640,ss=1):
 tmp=p/'job.json'
 assert not tmp.exists() and not (p/(name+'.job')).exists()
 data={}
 for k in idx:
  data[str(k)]=frame(k)
 (p/(name+'.json')).write_text(json.dumps(data,separators=(',',':')),'utf8')
 (p/'pending.json').write_text(json.dumps(dict(id=name,frames=idx,w=w,ss=ss)),'utf8')
 (p/'pending.json').rename(tmp)
def sheet(name,idx,cols=4,w=336):
 h=w*9//16
 im=Image.new('RGB',(w*cols,h*((len(idx)+cols-1)//cols)))
 for i,k in enumerate(idx):
  path=pic(name,k)
  if path.exists():
   with Image.open(path) as f:im.paste(f.resize((w,h)),(w*(i%cols),h*(i//cols)))
 im.save(p/(name+'.jpg'),quality=96)
def trial(name,idx=None,w=640,cols=4,ss=1):
 if idx is None:idx=[112,152,162,169,173,175,177,178,179,180,181,182,183,185,189,195,205,216,231,251,269,278,307,346,369,392,403,426,451,466,485,504,528,556,582,607]
 start(name,idx,w,ss)
 for m in range(1800):
  if pic(name,idx[-1]).exists():break
  if name+' error' in (p/'render.log').read_text('utf8'):raise RuntimeError(name)
  time.sleep(.12)
 sheet(name,idx,cols)
if __name__=='__main__':trial(sys.argv[1])
