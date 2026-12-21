from pathlib import Path
import math,sys,time,csv
work=Path(__file__).resolve().parent
last=work.parent/'chapter-eight-fall-eye'
sys.path.insert(0,str(last))
import slow as m
from slow import np,cv2,Image,ImageDraw,paste,draw_divider,smooth as e,shot,orbit,resolve,ff,media,proof,encoder
from math import pi,sin,cos,tan,radians
state=m.flight.get(m.clock(376))
yaw=m.nv.theta+.092*(1-math.exp(-129/60))
raw=work/'raw';raw.mkdir(exist_ok=True)
start=134287
def ncols(k):return 960+round(960*e(k,2,51))
def altura(k):return state.pos-(3.85+state.pos)*e(k,40,121)
def pitch(k):return -90+93*e(k,56,142)
class Reset(m.Camera):
    def __init__(self,mult):
        orig=m.make_shader
        def reset_shader():
            s=orig()
            s=s.replace('uniform float spread;','').replace('bool left=gl_FragCoord.x<uResolution.x*.5;','')
            s=s.replace('uv.x+=(left?.5:-.5)*spread;','').replace('left?tilt:vec2(0.,1.)','tilt')
            return s
        import fall
        fall.make_shader=reset_shader
        try:super().__init__(mult)
        finally:fall.make_shader=orig
    def frame(self,k):
        w=ncols(round(k));b=(0,0,w*self.factor,1080*self.factor);self.ctx.viewport=b
        p=self.p;p['uResolution'].value=b[2:]
        p['uTanHalfFov'].value=w/1920*tan(radians(54))
        pitch0=radians(pitch(k))
        p['tilt'].value=(cos(pitch0),sin(pitch0))
        u=e(k,4,57)
        rap=math.asinh(state.p)*(1-u)
        coord=state.ctcoord*(1-e(k,14,55))
        s=altura(k);inner=int(s>-.3)
        st=m.phys.State(0,0,inner,s if inner else -3.18-s,coord,math.cosh(rap),math.sinh(rap))
        p['camera'].value=(0.,0.,st.pos) if inner else (-8.9,st.pos,0.)
        p['boostPair'].value=(st.gamma,st.p)
        p['initialChart'].value=inner
        p['initialGap'].value=m.gap(st)
        self.shoot(coord/5.)
        if self.factor==2:return self.get(w)
        im=np.frombuffer(self.fbo.read(viewport=b,components=3,alignment=1),np.uint8).reshape(1080,w,3)[::-1]
        return im,[]
def cache(k,rgb,data):
    dest=raw/f'{k}.rgb'
    rgb.tofile(dest.with_suffix('.part'))
    dest.with_suffix('.part').rename(dest)
    with (raw/'stats.csv').open('a',newline='') as f:csv.writer(f).writerow([k,*data])
def render():
    cam=Reset(2)
    samples=[0,6,12,16,20,24,28,32,36,41,45,50,54,58,63,69]
    sheet=Image.new('RGB',(1280,720))
    t=time.monotonic()
    for k in samples+ [k for k in range(70) if k not in samples]:
        im,stat=cam.frame(k)
        if k==0:
            original=np.fromfile(last/'slow/rgb/376.rgb',np.uint8).reshape(1080,1920,3)
            print('ref',cv2.absdiff(original[:,:960],im).mean())
        if k in samples:
            j=samples.index(k)
            print(k,round(time.monotonic()-t,2),stat,flush=True)
            sheet.paste(Image.fromarray(im).resize((round(im.shape[1]/6),180)),(320*(j%4),180*(j//4)))
            sheet.save(work/'reset.jpg',quality=95)
        cache(k,im,stat)
if __name__=='__main__':render()
