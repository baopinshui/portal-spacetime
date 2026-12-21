from pathlib import Path
import json,time,math,sys
from math import pi,atan,atan2,cos,sin,tan,exp,log
import numpy as np
from PIL import Image
p=Path(__file__).resolve().parent
root=p.parents[1]
prior=p.parent/'chapter-eight-pocket-orbit'
scene=json.loads((prior/'next.json').read_text('utf8'))
C=scene['settings']['lightSpeed']
first=141067; end=141570; N=end-first; cuts=[0,65,330,N]
A,B=[np.array(m['center']) for m in scene['mouths']]
M=(A+B)/2
last=json.loads((prior/'take.json').read_text('utf8'))[first-140210]
cam=last['camera']
q0=B+(np.array(cam['state']['q'])-A)*.5
t0=cam['coordinateTime']/(2*C)
a0=atan2(q0[2]-M[2],q0[0]-M[0])
speed=2*pi/397
def smooth(k,a,b):
    u=min(1.,max(0.,(k-a)/(b-a)))
    return u**3*(10+u*(-15+6*u))
def ramp(x,d):
    if x<=0:return 0.
    if x>=d:return x-d/2
    u=x/d
    return d*u**4*(2.5+u*(-3+u))
def mix(a,b,u):return a+(b-a)*u
def loc(k):return t0+(.5*k+.5*ramp(k-67,172))/60
def ruler(k):return .5+.5*smooth(k,67,239)
launch=loc(N)
duration=126/60
meet=launch+duration
def setting(k):
    # First change the clock offset. After the earlier B image has returned
    # through its gate, prepare the next launch and finish synchronizing.
    w=smooth(k,290,464)
    epoch=mix(74+32/60,launch,w)
    d=mix(5.4,duration,w)
    t=loc(k)
    phase=(2*t-epoch)*smooth(k,134,355)
    fixed=mix(phase,epoch+d,smooth(k,356,474))
    return {'fixed':fixed,'retime':[epoch,5.4/d,smooth(k,270,404)],'lag':(epoch+d-fixed)/2}
def frame(k):
    # At the edit point use the adjacent flat chart. The old camera has
    # already crossed A. Its spatial and temporal units halve together.
    span=(pi/2-a0-.026)/speed
    angle=a0+speed*(k-ramp(k-span+56,112))
    t=smooth(k,70,318)
    r=mix(1.685,6.77,t)
    y=.48+.85*smooth(k,0,94)-.4*smooth(k,139,361)
    eye=M+np.array([r*cos(angle),y,r*sin(angle)])
    target=M+np.array([.20*smooth(k,156,214)*(1-smooth(k,231,310)),mix(.09,.49,smooth(k,94,186))-.08*smooth(k,254,335),0])
    u=target-eye;fw=u/np.linalg.norm(u)
    rt=np.cross(fw,[0,1,0]);rt/=np.linalg.norm(rt)
    up=np.cross(rt,fw)
    fov=88+22*smooth(k,4,149)-22*smooth(k,172,361)
    camera={**cam,'state':{**cam['state'],'q':eye.tolist(),'ruler':ruler(k)},'forward':fw.tolist(),'up':up.tolist(),'E':[[0,*e] for e in [rt,up,fw]],'coordinateTime':loc(k)*C,'properTime':cam['properTime']+k*C/60}
    return {**setting(k),'fov':fov,'camera':camera}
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
def trial(name,idx=[0,10,23,38,54,65,83,98,117,132,143,159,174,189,202,215,227,241,275,300,304,319,330,360,375,407,420,445,460,471,491,502]):
    start(name,idx)
    for cnt in range(220):
        if (p/'frames'/name/('%04d.png'%idx[-1])).exists():break
        if name+' error' in (p/'render.log').read_text():raise ValueError('render error')
        time.sleep(.1)
    sheet(name,idx)
if __name__=='__main__':
    print('timeline',N,t0,launch,meet,cam['state']['q'],q0)
    print('frame alignment',np.max(np.abs(np.array(cam['E'])-frame(0)['camera']['E'])))
    trial(sys.argv[1])
