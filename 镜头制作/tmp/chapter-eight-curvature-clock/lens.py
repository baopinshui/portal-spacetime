from pathlib import Path
import sys,math,os
wd=Path(__file__).resolve().parent
lock=wd.parent/'rindler-scene-lock'
sys.path.insert(0,str(lock))
import shot
from shot import gl,Image,np
# 8 metres in the scene corresponds to the two grid intervals on the preceding Rindler diagram.
C,G,H=5.,2.45,8.
R0=C*C/G
R1=R0+H
rate=R1/R0
def shader():
    src=shot.build_original()
    s=src.replace('m==0?-1./25.:-1./33.',f'm==0?-1./{R0}:-1./{R1}')
    s=s.replace('horizon=-28.18',f'horizon={-3.18-R0}').replace('24.68',str(R0-.32))
    s=s.replace('t=a.time-25.*asinh',f't=a.time-{R0}*asinh').replace('horizon)/25.',f'horizon)/{R0}')
    s=s.replace('t*=33./25.',f't*={rate}').replace('t*=25./33.',f't*={1/rate}').replace('rapid=t/25.',f'rapid=t/{R0}')
    # Extra target stores only the first mouth's transfer. Exterior occlusion remains on the actual rays.
    s=s.replace('bool forceOn;',"""layout(location=2) out vec4 field;
    bool forceOn;
    vec3 sectionIntegral=vec3(0.);
    
    int portalNumber=0;
    """+ (wd/'volume.glsl').read_text('utf8'))
    s=s.replace('Z=next;p=momentum;distance+=h*thickness;count++;','''if(portalNumber==1 && chart!=3 && forceOn){
        sampleSection(chart,Z[si],next[si],h*v0[si],h*v1[si],thickness*h*length(F.yzw)*pgMetric(pair,chart,pgUnitDecode(chart,Z)).N);
    }
    Z=next;p=momentum;distance+=h*thickness;count++;''')
    s=s.replace('hops++;','hops++;portalNumber=hops;').replace('frag=vec4(c,1.);','field=vec4(sectionIntegral,float(sectionIntegral.z>0.));frag=vec4(c,1.);')
    s=s.replace("c=shiftRGB(c,D)*(D*D*D);","")
    return s
shot.build_original=shot.source
shot.source=shader
class Lens(shot.Shot):
    def __init__(self,width=960):
        super().__init__(width)
        self.fbo=self.ctx.framebuffer(list(self.fbo.color_attachments)+[self.ctx.texture((self.w,self.h),4,dtype='f4')])
        self.fbo.use()
        self.p['budget'].value=3072
    def view(self,dist,pitch,fov,y=.82,azi=-.22,yaw=0):
        self.pose((-8.9+dist*math.sin(azi),y,dist*math.cos(azi)),pitch,fov,yaw)
    def picture(self,t,jitter=(0,0)):
        self.shoot(t,jitter)
        sl=slice(self.w//4,3*self.w//4)
        col=self.capture()[:,sl].copy()
        mat=np.frombuffer(self.fbo.read(components=4,attachment=2,dtype='f4'),np.float32).reshape(self.h,self.w,4)[::-1,sl].copy()
        report=self.report()[:,sl]
        return col,mat,report

def color(q):
    rgb=np.clip(1.5-np.abs(4*q[:,:,None]-np.array([3.,2.,1.])),0,1)
    return np.rint(rgb*255).astype(np.uint8)
