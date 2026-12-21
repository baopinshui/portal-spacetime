from model import *
from orbit import Camera,shot,align_faces
from functools import lru_cache
def source():
    src=align_faces(shot.build_original())
    s=src.replace('m==0?-1./25.:-1./33.',f'm==0?-1./{A}:-1./{A+8}')
    s=s.replace('horizon=-28.18',f'horizon={-3.18-A}').replace('24.68',str(A-.32))
    s=s.replace('t=a.time-25.*asinh',f't=a.time-{A}*asinh').replace('horizon)/25.',f'horizon)/{A}')
    s=s.replace('t*=33./25.',f't*={B}').replace('t*=25./33.',f't*={1/B}').replace('rapid=t/25.',f'rapid=t/{A}')
    dust=(w/'dust.glsl').read_text()
    front,back=dust.split('void falling')
    s=s.replace('bool forceOn;', 'bool forceOn;\n'+front+(w/'inside.glsl').read_text()+'\n')
    s=s.replace('Hit exterior(', 'void falling'+back+'\nHit exterior(')
    s=s.replace('plate(a,12,h);plate(a,13,h);','''plate(a,12,h);plate(a,13,h);
    if(!a.acc)boxHit(a,obj(16,0).yzw,obj(16,5).xyz,16,h);''')
    s=s.replace('Hit hit=exterior(leg,cut);','Hit hit=exterior(leg,cut); if(leg.acc)falling(leg,hit);')
    s=s.replace('if(hit.row<14){','if(hit.row==16&&branch>=0){done=true;break;} if(hit.row<14||hit.row==16){')
    s=s.replace('Z=next;p=momentum;distance+=h*thickness;count++;','''if(chart==1&&forceOn){
         vec4 at;
         if(throatDust(pgUnitDecode(chart,Z),pgUnitDecode(chart,next),p.yzw,momentum.yzw,at)){
            Z=at; F=frame; count++;return;
         }
      }
      Z=next;p=momentum;distance+=h*thickness;count++;''')
    s=s.replace('float speed=length(F.yzw);','''if(branch>=0){energy*=G.N/pgMetric(0,chart,Z).N;done=true;break;}
            float speed=length(F.yzw);''')
    s=s.replace('float D=1./energy;', '''if(branch>=0){
        nearestRow=16;nearestPosition=matPoint;nearestDirection=matRay;nearestNormal=matNorm;nearestReading=matRead;
        shadeObjectHit(dist,0.,c);energy*=matRatio;
    }
    float D=1./energy;''')
    s=s.replace('c=shiftRGB(c,D)*(D*D*D);','''if(branch>=0)c=shiftRGB(c,D)*(D*D*D);
        else c=shiftRGB(c,D)*clamp(D*D*D,.5,2.);''')
    s=s.replace('vec4(float(invalid),float(hops),error,D)','vec4(float(invalid),float(branch+1),error,D)')
    s=s.replace('vec2 uv=(2.*(gl_FragCoord.xy+jitter)-uResolution)/uResolution.x;', 'vec2 uv=(2.*(gl_FragCoord.xy+jitter)-uResolution)/(uResolution.y*16./9.);')
    s=s.replace('distance*uTanHalfFov/uResolution.x','distance*uTanHalfFov/(uResolution.y*16./9.)')
    assert '1.784' in s and 'if(throatDust' in s
    return s
shot.source=source
@lru_cache(1)
def atlas():return tables()
class Renderer(Camera):
    def __init__(self,factor):
        super().__init__(32)
        self.factor=factor
        self.w=1920*factor;self.h=1080*factor
        self.fbo=self.ctx.framebuffer([self.ctx.texture((self.w,self.h),4,dtype='f1'),self.ctx.texture((self.w,self.h),4,dtype='f4')])
        self.fbo.use()
        self.maps=[]
        for i,(name,data) in enumerate(zip(('rail','tube'),atlas()),1):
            tex=self.ctx.texture((data.shape[1],data.shape[0]),4,data=data.tobytes(),dtype='f4')
            tex.repeat_x=tex.repeat_y=False;tex.use(i);self.p[name].value=i;self.maps.append(tex)
        self.mat.use(0)
        self.p['budget'].value=4096
    def picture(self,k):
        t,eye,pitch,fov=camera(k)
        self.pose(eye,pitch,fov)
        m=width(k)*self.factor
        self.ctx.viewport=(0,0,m,self.h)
        self.p['uResolution'].value=(m,self.h)
        self.shoot(t)
        rect=(0,0,m,self.h)
        pic=np.frombuffer(self.fbo.read(viewport=rect,components=3,alignment=1),np.uint8).reshape(self.h,m,3)[::-1]
        metrics=np.frombuffer(self.fbo.read(viewport=rect,attachment=1,components=4,dtype='f4'),np.float32).reshape(self.h,m,4)
        failed=cv2.countNonZero(metrics[:,:,0])
        b=cv2.minMaxLoc(metrics[:,:,1])[1]
        err=cv2.minMaxLoc(metrics[:,:,2])[1]
        low,high,*_=cv2.minMaxLoc(metrics[:,:,3])
        if failed or low<=0 or err>.001 or not np.isfinite(metrics).all():
            print('invalid',k,failed,err,low,high,metrics[metrics[:,:,0]!=0][:4],flush=True)
            if failed:print(np.argwhere(metrics[:,:,0])[:3])
            raise ValueError(k)
        if self.factor>1:pic=cv2.resize(pic,(width(k),1080),interpolation=cv2.INTER_AREA)
        return pic,[int(b),err,low,high]
if __name__=='__main__':
    cam=Renderer(1)
    sheet=Image.new('RGB',(1440,1080))
    for i,k in enumerate([0,213,288,356,433,490,630,748,826,910,980,1060,1150,1235,1343,1450,1500,1594]):
        t=time.time();pic,stats=cam.picture(k)
        print(k,round(time.time()-t,3),stats,flush=True)
        img=Image.fromarray(pic)
        if i<5:
            if i<4:sheet.paste(img.resize((480,270),Image.Resampling.LANCZOS),(480*(i%3),270*(i//3)))
            elif i==4:sheet.paste(img.resize((480,270),Image.Resampling.LANCZOS),(480,270))
        else:sheet.paste(img.resize((240,270),Image.Resampling.LANCZOS),(240*((i-1)%6),270*(1+(i-1)//6)))
        sheet.save(w/'sample.jpg',quality=93)
