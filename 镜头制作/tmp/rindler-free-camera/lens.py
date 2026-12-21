from drop import *
import sys,os,subprocess as sp
old=here.parent/'rindler-scene-lock'
sys.path.insert(0,str(old))
import build
from shot import Shot
from movie import Film,ff
from PIL import Image
def gap(st):
    if st.chart==0:
        return flight.b_light+A*log(upper/(st.pos+28.18))-st.ctcoord
    s=st.pos
    delay=.5*(a-s)*float(wg@(1./N(.5*(a-s)*xg+.5*(s+a))))
    return flight.b_light*B-delay-st.ctcoord
def source(use_fast=True):
    shader=build.source()
    head=shader[:shader.index('void main(){')]
    head=head.replace('distance*uTanHalfFov/uResolution.x','distance*3.*uTanHalfFov/uResolution.x')
    defs=''
    for name,array in zip(['GLX','GLW'],np.polynomial.legendre.leggauss(6)):
        defs+='const float '+name+'[6]=float[6]('+','.join('%.16f'%x for x in array)+');\n'
    launch=(here/'axial.glsl').read_text('utf8')
    if not use_fast:launch=launch.replace('upperCycles(chart,q,v,t,energy,dist,hops);','')
    tail=shader[shader.index('    vec3 c=vec3(0.);',shader.index('void main(){')):]
    tail=tail.replace('Leg leg=Leg','if(t<=0.)restCycles(q,v,t,dist,hops);\n            Leg leg=Leg')
    return head+defs+launch+tail
import shot
shot.source=source
def setparams(obj):
    obj.p['budget'].value=4096
    obj.p['lowTime'].value=flight.b_light+A*log(upper/lower)
    obj.pose(72.)
class Both:
    def pose(self,fov=72.,azimuth=60.,*etc):
        p=self.p
        if etc:return
        a=math.radians(azimuth)
        p['forward'].value=(math.sin(a),0.,-math.cos(a))
        p['rightDir'].value=(math.cos(a),0.,math.sin(a))
        p['uTanHalfFov'].value=math.tan(math.radians(fov*.5))
    def shoot(self,u,jitter=(0.,0.)):
        st=flight.get(u)
        p=self.p
        p['boostPair'].value=(st.gamma,st.p)
        p['parity'].value=(-1.)**st.n
        p['camera'].value=(0.,0.,st.pos) if st.chart else (-8.9,st.pos,0.)
        p['initialChart'].value=st.chart
        if 'initialGap' in p:p['initialGap'].value=gap(st)
        p['time5'].value=st.ctcoord
        p['jitter'].value=jitter
        self.va.render(vertices=3)
class Preview(Both,Shot):
    def __init__(self,w=960):
        super().__init__(w)
        setparams(self)
class Stream(Both,Film):
    def __init__(self):
        super().__init__()
        setparams(self)
    def get_frame(self,u):
        self.shoot(u)
        self.compute.run(120,135,1)
        self.ctx.memory_barrier()
        raw=self.final.read()
        data=np.frombuffer(self.tiles.read(),np.float32).reshape(-1,8)
        status,hops,err,hi=data.max(axis=0)[:4]
        lo=data[:,4].min()
        if status or err>1.e-3 or not np.isfinite(data).all() or lo<=0:
            d=self.report()
            bad=np.argwhere((d[:,:,0]>0)|(d[:,:,2]>.001))
            print('audit',u,len(bad),bad[:5],d[tuple(bad[0])] if len(bad) else 'nonfinite',flush=True)
            raise RuntimeError([u,status,hops,err,lo,hi])
        return raw,[int(status),int(hops),float(err),float(lo),float(hi)]
if __name__=='__main__':
    shot=Preview()
    for n in [0,110,155,173,180,185,220,298,402,455,500,520,530,538,539]:
        shot.still(n/60,f's{n}')


