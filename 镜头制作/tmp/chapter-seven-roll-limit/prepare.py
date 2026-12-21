from pathlib import Path
from copy import deepcopy
import json, math, os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator

w=Path(__file__).resolve().parent
prev=w.parent/'chapter-seven-roll-three'
base=117438
total=118654-base
push=56
cross=829.5
camcross=894.5
dt=1/60
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,x):p.write_text(json.dumps(x,separators=(',',':')),'utf8')
def ease(k,a,b):
    u=float(np.clip((k-a)/(b-a),0,1));return u**3*(10-15*u+6*u*u)
def thickness(k):
    u=float(np.clip((k-298)/(623-298),0,1))
    return .3*(1-u*u*(3-2*u))*math.exp(-2*u*u)
def material(k):return 1-ease(k,58,99)
def field(k):return ease(k,88,151)*(1-ease(k,549,621))
def story(k):
    u=float(np.clip((k-910)/90,0,1))
    return min(k,910)+90*(u-.90*(u**3-.5*u**4))+.10*max(k-1000,0)
def rotation(t):
    a=.25*t
    return np.array([[-math.cos(a),-math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,-1]])
def norm(a):return a/np.linalg.norm(a)
def basis(f):
    f=norm(f);r=norm(np.cross(f,[0,1,0]));return np.array([r,np.cross(r,f),f])
def spline(keys,values):return PchipInterpolator(keys,values,axis=0)
eyePath=spline([0,30,140,268,545,625,715,810,845],
 [[-3,2.4,10],[-3,2.4,10],[-1.4,2.68,8.4],[-.15,2.3,7.6],[-.05,1.9,7.65],
  [-.18,1.56,7.10],[-.95,1.05,4.45],[-1.7,.68,2.028],[-1.77,.61,1.188]])
lookPath=spline([0,66,189,545,660,740,830],[[ -3,.78,3.23],[-3,.74,2.95],[-3,.28,0],[-3,.31,0],[-2.75,.39,2.8],[-2.28,.17,2.25],[-2.2,.08,-.02]])
def camera(k,last,epoch):
    clock=story(k)
    if k<=845:eye=eyePath(k)
    else:
        a=ease(k,845,1040);eye=np.array([-1.77+.16*a,.61-.16*a,(camcross-clock)*.024])
    f0=np.asarray(last['camera']['E'])[2,1:]
    f1=norm(lookPath(min(k,830))-eye)
    aim=np.array([-2.2,.045,(cross-clock)*.024])
    f=norm((1-ease(k,718,829))*f1+ease(k,718,829)*norm(aim-eye))
    f=norm((1-ease(k,0,65))*f0+ease(k,0,65)*f)
    rest=basis(f)
    if k>camcross:
        rot=rotation(epoch+(camcross+1)/60)
        eye=np.array([3.,0.,0.])+rot@(eye-[-3,0,0]);rest=rest@rot.T
        t=ease(k,909,1125)
        probe=np.array([3.,0.,0.])+rotation(epoch+(cross+1)/60)@np.array([.8,0.,(cross-clock)*.024])
        if t>0:
            initial=eye-probe
            angle=math.atan2(initial[0],initial[2])-2.58*t
            horizontal=np.hypot(initial[0],initial[2])+2.3*t
            eye=probe+np.array([horizontal*math.sin(angle),initial[1]+.42*t,horizontal*math.cos(angle)])
            front=norm(probe+np.array([-.24*t,.045,0])-eye)
            join=ease(k,909,955);front=norm((1-join)*rest[2]+join*front)
            up=norm((1-t)*(rot@np.array([0.,1.,0.]))+t*np.array([0.,1.,0.]))
            right=norm(np.cross(front,up));rest=np.stack([right,np.cross(right,front),front])
    return eye,rest

def hook(source,needle,replacement):
    assert source.count(needle)==1,needle
    return source.replace(needle,replacement)
def shader(source):
    declarations=(w/'field.glsl').read_text('utf8')
    source=hook(source,'void shadeObjectHit(',declarations+'\nvoid shadeObjectHit(')
    source=hook(source,'  if(solidNearest){esShade(K,rayScale,color,sourceEnergy);return;}',
                '  if(probeHit){color=probeColor;sourceEnergy=1.;return;}\n  if(solidNearest){esShade(K,rayScale,color,sourceEnergy);return;}')
    source=hook(source,'solidNearest=false;nearestRow=-1;int nextRow','probeHit=false;solidNearest=false;nearestRow=-1;int nextRow')
    source=hook(source,'esSurface(chart,ro,rd,rayTime,rayDT,solidBest);',
                'if(filmState.x>0.){esSurface(chart,ro,rd,rayTime,rayDT,solidBest);solidOpacity*=filmState.x;}')
    source=hook(source,'if(solidNearest)best=min(best,solidBest);return best;',
                'if(solidNearest)best=min(best,solidBest);if(filmState.z<7.5&&chart==0)marker(ro,rd,rayDT,best);return best;')
    source=hook(source,'externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);',
        'if(uParams.y==0.){thinRoll(hitMouth,q,v,rayDT,rayTime,rayScale);events++;continue;}externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);')
    source=hook(source,'  float speed=length(v);if(!(speed>1.e-16)',
        '  if(uParams.y==0.){if(v.z==0.)return FAR;float t=-p.z/v.z;return t>2.e-5&&t<cutoff&&length(p.xy+t*v.xy)<=uParams.x?t:FAR;}\n  float speed=length(v);if(!(speed>1.e-16)')
    source=hook(source,'      q=Z.yzw;rayTime=Z.x;float speed=',
        '      if(filmState.y>0.)sampleLayer(chart,(q+Z.yzw)*.5,dt);\n      q=Z.yzw;rayTime=Z.x;float speed=')
    source=hook(source,'  outColor=vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.);',
        '  vec3 display=pow(clamp(col,0.,1.),vec3(1./2.2));outColor=vec4(fieldLight+fieldTrans*display,1.);')
    return source

def make(case,main):
    old=prev/case;cap=w/('main' if main else case);cap.mkdir(exist_ok=True)
    cfg=read(old/'render.json');frames=read(old/'frames.json');last=frames[-1];before=frames[-2]
    for tex in cfg['textures']+cfg['cutTextures']:
        dst=cap/tex['file']
        if not dst.exists():os.link(old/tex['file'],dst)
    src=(old/'solid.frag').read_text('utf8')
    (cap/'solid.frag').write_text(shader(src) if main else src,'utf8')
    width,height=(1920,1080) if main else (640,1080)
    cfg['resolution']=[width,height]
    u0=last['uniforms'];epoch=u0['uEpochSeconds']['args'][0]
    tex=last['textures'][0];table=np.fromfile(old/tex['file'],'float32')
    slope=(table-np.fromfile(old/before['textures'][0]['file'],'float32')).astype('float64')
    out=[]
    for k in range(total if main else push):
        row={'textures':[],'uniforms':{}};u=row['uniforms']
        def put(name,args):u[name]={'kind':u0[name]['kind'],'args':args}
        if k==0:u.update(deepcopy(u0))
        t=epoch+((story(k) if main else k)+1)*dt
        tab=deepcopy(tex);tab['file']=f'objects-{k:04}.bin';row['textures']=[tab]
        (table+slope*(k+1)).astype('float32').tofile(cap/tab['file'])
        if k==0:row['textures']=[r for r in cfg['textures'] if r['unit']!=0]+row['textures']
        st,fd,_,scale=u0['uSolidTime']['args'][0];idx=int((t-st)//fd)
        put('uSolidFrame',[idx]);put('uEpochSeconds',[t]);put('uSolidTime',[[st,fd,t-st-idx*fd,scale]])
        for name in ('uCenters[0]','uClocks[0]','uProperRanges[0]'):
            end=np.asarray(u0[name]['args']);older=np.asarray(before['uniforms'][name]['args'])
            put(name,(end+(k+1)*(end-older)).tolist())
        if main:
            eye,rest=camera(k,last,epoch)
            put('uCamQ',[eye.tolist()]);put('uCamRest',[False,rest.flatten().tolist()])
            for name,v in zip(('uCamRight','uCamUp','uCamForward'),rest):put(name,[[0.,*v]])
            put('uTanHalfFov',[.705-.045*ease(k,610,800)])
            put('uProperScreenAspect',[height/width]);a=thickness(k)
            put('uParams',[[2.,a,2*a/math.pi]])
            u['filmState']={'kind':'uniform4fv','args':[[material(k),field(k),(cross-story(k))*.024,epoch+(cross+1)*dt]]}
        out.append(row)
    write(cap/'render.json',cfg);write(cap/'frames.json',out)
if __name__=='__main__':
    make('si_soft_roll',True)
    for case in ('rel_roll','si_hard_roll'):make(case,False)
