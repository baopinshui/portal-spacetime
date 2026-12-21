from pathlib import Path
import sys, math, csv, time
wd=Path(__file__).resolve().parent
aligned=wd.parent/'chapter-eight-aligned'
sys.path.insert(0,str(aligned))
from video import *
import orbit,shot
sys.path.insert(0,str(aligned))
from move import approach
from batch import resolve
from math import log,exp,radians
from release import w as weights,x as nodes
from functools import lru_cache
from PIL import ImageDraw
edge=132292
cuts2=[0,245,418,605,922,1135,1425]
mid=A+4
horizon_time=(L+A*log(U/mid))/C
lastPose=approach(1594)
theta=math.atan2(lastPose[1][0]+8.9,lastPose[1][2])
t0=169
freeze=415
def optical(k):
    if k<54:return lastPose[0]*(1-smooth(k,16,54))
    if k<=t0:return 0.
    # Unit speed, then progressively slow as the limiting ray is approached.
    p=(min(k,freeze)-t0)/(freeze-t0)
    return (horizon_time-.0001)*(1-(1-p)**2.45)
def setup(k):
    u=smooth(k,15,80);split=smooth(k,111,165)
    dim=960+round(960*(u-split))
    return dim,split
def lens(k,view):
    n,r=setup(k)
    if view==2:
        # Angular magnification follows the approaching horizon, with a gentle start.
        depth=(horizon_time-optical(k))/(horizon_time-optical(256))
        return (348,348),(-8.9,.82,0.),90.,.29*depth**(.62*smooth(k,256,302))
    a0=theta+.092*(1-exp(-max(k-15,0)/60))
    f=smooth(k,35,144)
    d=4.15*(1-f)
    h=-2.82+3.64*smooth(k,36,133)
    eye=(-8.9+d*math.sin(a0),h,d*math.cos(a0))
    pitch=lastPose[2]+(90-lastPose[2])*smooth(k,19,142)
    if view==1:
        pitch=-68-22*smooth(k,111,165)
        n=960
    # tangent of the horizontal half-field, adjusted for the sliding crop.
    tan=(n/1920)*math.tan(radians(60-6*smooth(k,38,124)))
    return (n,1080),eye,pitch,tan
def build():
    s=orbit.align_faces(shot.build_original())
    s=s.replace('m==0?-1./25.:-1./33.',f'm==0?-1./{A}:-1./{A+8}')
    s=s.replace('horizon=-28.18',f'horizon={-3.18-A}').replace('24.68',str(A-.32))
    s=s.replace('t=a.time-25.*asinh',f't=a.time-{A}*asinh').replace('horizon)/25.',f'horizon)/{A}')
    s=s.replace('t*=33./25.',f't*={B}').replace('t*=25./33.',f't*={1/B}').replace('rapid=t/25.',f'rapid=t/{A}')
    # Full trips in the straight, empty cylinder before gravity switched on.
    code=(wd.parent/'rindler-free-camera/axial.glsl').read_text()
    code=code[code.index('void restCycles'):code.index('void main()')]
    code=code.replace(',fl=mod(num,2.)==0.?1.:-1.','').replace('fl*(pos+lengthRay*v.xz);v.xz*=fl;','(pos+lengthRay*v.xz);')
    s=s.replace('void main(){',code+'void main(){').replace('Leg leg=Leg','if(t<=0.)restCycles(q,v,t,dist,hops);\n            Leg leg=Leg')
    s=s.replace('uniform float uTanHalfFov','uniform float gain,resetMix;\nuniform float uTanHalfFov')
    s=s.replace('c=shiftRGB(c,D)*(D*D*D);','float power=D*D*D;c=shiftRGB(c,D)*mix(power,clamp(power,.5,2.),resetMix)*gain;')
    return s
class Optics(orbit.Camera):
    def __init__(self,factor):
        shot.source=build
        super().__init__(32)
        self.p['budget'].value=32768
        self.p['uStep'].value=.0015
        self.factor=factor
        self.w=1920*factor;self.h=1080*factor
        self.fbo=self.ctx.framebuffer([self.ctx.texture((self.w,self.h),4,dtype='f1'),self.ctx.texture((self.w,self.h),4,dtype='f4')])
        self.fbo.use();self.mat.use(0)
        if factor==2:self.get=resolve(self)
    def image(self,k,j,gain=1.):
        (n,h),eye,pitch,tan=lens(k,j)
        # Use the limiting yaw at the common axis, avoiding the undefined azimuth.
        yaw=theta+.092*(1-exp(-(min(k,144)-15)/60))
        self.pose(eye,pitch,2*math.degrees(math.atan(tan)),math.degrees(-yaw) if k>=144 else 0)
        m=self.factor
        box=(0,0,n*m,h*m)
        self.ctx.viewport=box
        self.p['uResolution'].value=box[2:]
        self.p['gain'].value=gain
        self.p['resetMix'].value=1-smooth(k,40,54)
        self.shoot(optical(k))
        if m==2 and h==1080:return self.get(n)
        pic=np.frombuffer(self.fbo.read(viewport=box,components=3,alignment=1),np.uint8).reshape(h*m,n*m,3)[::-1]
        x=np.frombuffer(self.fbo.read(viewport=box,attachment=1,components=4,dtype='f4'),np.float32).reshape(h*m,n*m,4)
        bad,b,err,hi=x.max(axis=(0,1));lo=x[:,:,3].min()
        if bad or err>.001 or lo<=0 or not np.isfinite(x).all():raise ValueError(k,j,bad,err,lo,hi)
        if m>1:pic=cv2.resize(pic,(n,h),interpolation=cv2.INTER_AREA)
        return pic,[float(i) for i in [b,err,lo,hi]]
def tests():
    cam=Optics(1)
    for j,items in enumerate([[0,60,104,145,165,180,210,250,300,340,385,415],[165,220,300,415],[277,320,360,415]]):
        pic=Image.new('RGB',(1200,338*((len(items)+3)//4)))
        for m,k in enumerate(items):
            rgb,a=cam.image(k,j)
            print(k,j,round(optical(k),6),np.round(a,6),flush=True)
            img=Image.fromarray(rgb)
            img.thumbnail((300,338),Image.Resampling.LANCZOS)
            pic.paste(img,(300*(m%4),338*(m//4)))
            pic.save(wd/f'test{j}.jpg',quality=95)
if __name__=='__main__':tests()
