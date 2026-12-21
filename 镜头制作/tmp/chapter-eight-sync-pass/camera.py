from pathlib import Path
import json,sys,time,math
from math import pi,sin,cos,atan,atan2,tan,exp,log
import numpy as np
from scipy.interpolate import CubicSpline
from PIL import Image
p=Path(__file__).resolve().parent;root=p.parents[1];prior=p.parent/'chapter-eight-zero-pair'
scene=json.loads((p/'base.json').read_text('utf8'))
cam=scene['camera'];C=scene['settings']['lightSpeed']
timing=json.loads((prior/'timing.json').read_text('utf8'))
first=141570;cuts=[0,252,504,769];N=cuts[-1];end=first+N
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
def frame(k):
    q=path(k)
    aim=mix(M,(A+bpos(k))*.5,smooth(k,0,64))
    aim=mix(aim,bpos(k),smooth(k,84,162))
    aim[0]-=1.23*smooth(k,125,219)+.57*smooth(k,232,367)+1.28*smooth(k,455,630)
    aim[1]=.41-.17*smooth(k,10,102)-.04*smooth(k,163,256)
    fov=88+35*smooth(k,13,102)-19*smooth(k,150,280)-35*smooth(k,315,505)-11*smooth(k,516,660)
    return view(k,q,aim,fov)
def start(name,idx,w=640,ss=1):
    tmp=p/'job.json'
    assert not tmp.exists() and not (p/(name+'.job')).exists()
    (p/'take.json').write_text(json.dumps([frame(k) for k in range(N)]),'utf8')
    (p/'pending.json').write_text(json.dumps(dict(id=name,frames=idx,w=w,ss=ss)),'utf8')
    (p/'pending.json').rename(tmp)
def sheet(name,idx,cols=4,w=336):
    h=w*9//16
    im=Image.new('RGB',(w*cols,h*((len(idx)+cols-1)//cols)))
    for i,k in enumerate(idx):
        path=p/'frames'/name/('%04d.png'%k)
        if path.exists():
            with Image.open(path) as f:im.paste(f.resize((w,h)),(w*(i%cols),h*(i//cols)))
    im.save(p/(name+'.jpg'),quality=96)
def trial(name,idx=None,w=640,cols=4):
    if idx is None:idx=[0,35,52,70,82,91,98,103,110,116,120,124,126,128,132,139,145,151,160,172,180,196,212,230,251,283,320,355,384,411,440,478,520,565,600,640,680,704,738,768]
    start(name,idx,w)
    for m in range(400):
        if (p/'frames'/name/('%04d.png'%idx[-1])).exists():break
        if name+' error' in (p/'render.log').read_text('utf8'):raise RuntimeError(name)
        time.sleep(.12)
    sheet(name,idx,cols)
if __name__=='__main__':trial(sys.argv[1])
