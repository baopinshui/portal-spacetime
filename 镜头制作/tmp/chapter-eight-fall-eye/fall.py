from pathlib import Path
import math,time,sys,csv
work=Path(__file__).resolve().parent
prev=work.parent/'chapter-eight-null'
sys.path.insert(0,str(prev))
import nullview as nv
from nullview import np,cv2,Image,shot,orbit,resolve,smooth
import worldline as phys
from worldline import A,B,upper,lower,flight,c,N,a,wg,xg
from math import log,sin,cos
raw=work/'rgb'
raw.mkdir(exist_ok=True)
start=133717
duration=450
release=duration-flight.count
retreat=57
split=86
def width(k):return 960+round(960*smooth(k,4,retreat))
def gap(st):
    if st.chart==0:
        return flight.b_light+A*log(upper/(st.pos+3.18+A))-st.ctcoord
    s=st.pos
    delay=.5*(a-s)*float(wg@(1./N(.5*(a-s)*xg+.5*(s+a))))
    return flight.b_light*B-delay-st.ctcoord
def make_shader():
    s=nv.build()
    head=s[:s.index('void main(){')]
    head=head.replace('uniform float gain,resetMix;', '')
    tail=s[s.index('    vec3 c=vec3(0.);',s.index('void main(){')):]
    tail=tail.replace('float power=D*D*D;c=shiftRGB(c,D)*mix(power,clamp(power,.5,2.),resetMix)*gain;','c=shiftRGB(c,D)*(D*D*D);')
    src=(work.parent/'rindler-free-camera/axial.glsl').read_text('utf8')
    src=src[src.index('uniform vec2 boostPair;'):src.index('// Before the switch')]
    src=src.replace('parity,','').replace('rA=25.3,rB=32.7,ratioB=33./25.',f'rA={lower},rB={upper},ratioB={B}')
    src=src.replace('1./33.',f'1./{A+8}').replace('/25.',f'/{A}').replace('50.*b',f'{2*A}*b').replace('33./r',f'{A+8}/r')
    src=src.replace('v.xz=-w*','v.xz=w*').replace('vec3(-x.x,.3,-x.y)','vec3(x.x,.3,x.y)')
    # Both tangents have the same world-space orientation on emergence.
    # Simultaneously resolve the distance to the limiting null ray and the
    # optical advance in the empty axial cylinder, including the throat.
    for key,values in zip(('GLX','GLW'),np.polynomial.legendre.leggauss(8)):
        head+='const float '+key+'[8]=float[8]('+','.join('%.16f'%x for x in values)+');\n'
    src=src.replace('i<6','i<8')
    launch=r"""
uniform float spread;
uniform vec2 tilt;
void main(){
    bool left=gl_FragCoord.x<uResolution.x*.5;
    vec2 p0=gl_FragCoord.xy+jitter;
    vec2 uv=(2.*p0-uResolution)/uResolution.x;
    uv.x+=(left?.5:-.5)*spread;
    vec2 ang=left?tilt:vec2(0.,1.);
    vec3 center=forward*ang.x+vec3(0.,ang.y,0.);
    vec3 localUp=-forward*ang.y+vec3(0.,ang.x,0.);
    vec3 n=normalize(center+(uv.x*rightDir+uv.y*localUp)*uTanHalfFov);
    float g=boostPair.x,p=boostPair.y;
    float e0=1./(g+p);
    float onePlus=n.y<0.?dot(n.xz,n.xz)/(1.-n.y):1.+n.y;
    float energy=e0+p*onePlus,t=time5,dist=0.,error=0.;
    vec3 q=camera,v=vec3(n.x,g*onePlus-e0,n.z)/energy;
    int chart=initialChart,hops=0,used=0;
    if(chart==1)v=vec3(v.x,-v.z,-v.y);
    upperCycles(chart,q,v,t,energy,dist,hops);
"""
    return head+src+launch+tail
class Camera(orbit.Camera):
    def pose(self):
        yaw=nv.theta+.092*(1-math.exp(-129/60))
        self.p['forward'].value=(-sin(yaw),0.,-cos(yaw))
        self.p['rightDir'].value=(cos(yaw),0.,-sin(yaw))
    def __init__(self,m=2):
        shot.source=make_shader
        super().__init__(32)
        self.factor=m
        self.w,self.h=1920*m,1080*m
        self.fbo=self.ctx.framebuffer([self.ctx.texture((self.w,self.h),4,dtype='f1'),self.ctx.texture((self.w,self.h),4,dtype='f4')])
        self.fbo.use()
        self.mat.use(0)
        self.p['budget'].value=32768
        self.p['uStep'].value=.0015
        self.p['lowTime'].value=flight.b_light+A*log(upper/lower)
        if m==2:self.get=resolve(self)
    def image(self,k,sub=0,*,proper=None):
        t=k+sub
        n=width(k)
        m=self.factor;box=(0,0,n*m,1080*m)
        self.ctx.viewport=box
        p=self.p
        p['uResolution'].value=box[2:]
        p['uTanHalfFov'].value=n/1920*math.tan(math.radians(54))
        p['spread'].value=smooth(t,split,137)
        pitch=math.pi*(.5-smooth(t,102,184))
        p['tilt'].value=(cos(pitch),sin(pitch))
        if k>=release:
            st=flight.get((k-release)/60 if proper is None else proper)
        else:
            # Reverse the optical switch-on for a continuous reset before release.
            ct=nv.optical(nv.freeze)*c*(1-smooth(t,26,82))
            st=phys.State(0.,0,0,.82,ct,1.,0.)
        p['camera'].value=(0.,0.,st.pos) if st.chart else (-8.9,st.pos,0.)
        p['boostPair'].value=(st.gamma,st.p)
        p['initialChart'].value=st.chart
        p['initialGap'].value=gap(st)
        self.shoot(st.ctcoord/c)
        if m==2:
            im,stats=self.get(n)
        else:
            im=np.frombuffer(self.fbo.read(viewport=box,components=3,alignment=1),np.uint8).reshape(1080,n,3)[::-1]
            data=np.frombuffer(self.fbo.read(viewport=box,attachment=1,components=4,dtype='f4'),np.float32).reshape(1080,n,4)
            status,hops,err,hi=data.max(axis=(0,1))
            lo=data[:,:,3].min()
            if status or err>1e-3 or not np.isfinite(data).all() or lo<=0:raise ValueError(k,status,err,hi,lo)
            stats=[float(x) for x in (hops,err,lo,hi)]
        return im,[st.proper,st.n,st.chart,st.gamma,gap(st),*stats]
def test():
    cam=Camera(1)
    sheet=Image.new('RGB',(1440,1620))
    for j,k in enumerate([0,40,73,106,126,144,166,188,193,232,280,308,311,315,348,377,381,410,427,433,438,444,447,449]):
        pic,data=cam.image(k)
        print(k,np.round(data,7),flush=True)
        im=Image.fromarray(pic);im.thumbnail((360,270),Image.Resampling.LANCZOS)
        sheet.paste(im,(360*(j%4),270*(j//4)))
        sheet.save(work/'scout.jpg',quality=95)
if __name__=='__main__':test()
