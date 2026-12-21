from pathlib import Path
import json,math,sys,re,ast
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(here.parent/'chapter-eight-rings/lib'))
import moderngl as gl
scene=json.loads((root/'剪辑/分镜/无限下落/第七节_无限下落_上下门初态.scene.json').read_text('utf8'))
src=(root/'portal_realtime_v3_3.html').read_text('utf8').splitlines()
def chunk(a,b):return '\n'.join(src[a-1:b])+'\n'
def glsl(f):return (here/f).read_text('utf8')+'\n'
def bodies():
    ids=['ground','box1','box2','platformB','clock1','sphere1','sphere2','sphere3']
    obj=[next(a for a in scene['objects'] if a['id']==key) for key in ids]
    R=scene['params']['R']; e=R+scene['params']['a']
    for j,m in enumerate(scene['mouths'][:2]):
        for sign in (-1,1):
            obj.append(dict(type='sphere',position=np.array(m['center'])+[sign*(e+.22*R),0.,0.],size=[.095*R]*3,color=[232/255,78/255,84/255],style=2,basis=m['basis']))
    for j,m in enumerate(scene['mouths'][:2]):
        obj.append(dict(type='label',position=np.array(m['center'])+np.array(m['basis'][1])*(e+.35*R),size=[.19*R,.25*R,.05*R],color=[232/255,78/255,84/255],style=j,basis=m['basis']))
    buf=np.zeros((len(obj)+2,18,4),'f4')
    for row,item in zip(buf,obj):
        basis=np.array(item.get('basis',np.eye(3)))
        row[0,1:]=item['position']
        row[2:5,1:]=basis
        row[5,:3]=item['size']
        row[6]=[*item['color'],dict(plane=4,box=2,sphere=1,clock=0,label=5)[item['type']]]
        row[7,1]=item['style']
        row[12,:3]=basis@[-.4,.85,.3]
    for i,(x,y,X,Y) in enumerate(ast.literal_eval(chunk(14788,14791).join(['[',']']))):
        a=np.array([x*.19,y*.25]);b=np.array([X*.19,Y*.25]);d=np.linalg.norm(b-a)
        buf[-2,i]=[*(a+b)/2,d/2+.019,.019];buf[-1,i,:2]=(b-a)/d
    return buf
def source():
    header="""#version 430
uniform float uTanHalfFov,uStep,time5;
uniform vec3 camera,forward,rightDir,upDir;
uniform vec2 uResolution,jitter;
uniform int uProperStages, budget;
const float uSceneScale=2.,uExposure=1.5,uFogDistance=0.,uRayMix=0.,uInvC=.2;
const int uObjectCount=14;
const vec3 uParams=vec3(2.,.3,.1909859317102744);
const int uProperMotionBits[1]=int[1](1),uProperPairs[1]=int[1](1);
uniform sampler2D uObjects;
layout(location=0) out vec4 frag;
layout(location=1) out vec4 stats;
bool forceOn;
"""
    throat=chunk(7882,7895)+chunk(7905,7905)+chunk(7959,7972)+chunk(8007,8154)
    throat=throat.replace('bool steadyControls=uProperConstant[2*pair]!=0&&uProperConstant[2*pair+1]!=0;','').replace(src[8103],'')
    throat=throat.replace(src[8122],'').replace(src[8123],'')
    throat=throat.replace('||frequencyLimitColor(-F.x*rayScale)>=0.','')
    # Match the step in lapse at tau=0 on the dense trajectory. At a jump
    # in lapse the spatial canonical momenta and the local photon energy
    # are continuous. The remaining trajectory uses the static metric.
    throat=throat.replace('if(boundary||turning){','if(boundary||turning||(forceOn&&next.x<=0.)){')
    throat=throat.replace('boundary=event<=1.;','''if(forceOn&&next.x<=0.){
      float f=Z.x/(Z.x-next.x);
      float d=v0.x+f*(2.*A.x+f*(3.*B.x+4.*f*C.x));
      f-=(Z.x/h+f*(v0.x+f*(A.x+f*(B.x+f*C.x))))/d;
      if(f<event){event=f;axis=-2;}
    }
    boundary=event<=1.;''').replace('if(axis==0)next.yz','if(axis==-2)next.x=0.;else if(axis==0)next.yz')
    controls="""
PC pgCachedControls(int m,float t){
 PC C;C.w=C.ad=C.wd=vec3(0.);C.a=vec3(0.,0.,forceOn ? (m==0?-1./25.:-1./33.) : 0.);
 return C;
}
"""
    shade=chunk(8252,8308)+chunk(8322,8322)+chunk(8349,8401)+chunk(8416,8438)+chunk(8441,8443)+chunk(8502,8535)+'}\n'
    shade=shade.replace('void shadeObjectHit(vec4 K,float rayScale,float pathLength,float hit,out vec3 color,out float sourceEnergy)','void shadeObjectHit(float pathLength,float hit,out vec3 color)')
    # Keep the v3.3 three-primary transfer near the visible range. Extend its
    # high-energy tail continuously to neutral and leave D and D^3 unbounded.
    shade=shade.replace('return shifted*(originalStrength/max(shiftedStrength,.001));','''float k=dot(color,vec3(.3,.6,.1));
    vec3 rgb=shifted*(k/shiftedStrength);
    float width=max(0.,log(D/1.22));
    return mix(rgb,vec3(k),1.-exp(-width*width*1.75));''')
    shade=shade.replace('max(453.,645./D)','645./D').replace('max(416.,510./D)','510./D').replace('max(380.,440./D)','440./D')
    # Apply the same integrated alternating waves as boxChecker to the
    # foreshortened ground. Avoid undersampling cells near the visible horizon.
    shade=shade.replace(src[8522],'''    vec2 width=(2.*fp/cell)*sqrt(vec2(1.)+viewDirection.xz*viewDirection.xz/(viewDirection.y*viewDirection.y+1.e-12));
    vec2 uv=pos.xz/cell;
    vec2 hi=1.-abs(mod(uv+width*.5,2.)-1.),lo=1.-abs(mod(uv-width*.5,2.)-1.);
    vec2 wave=(hi-lo)/width;
    checker=.5-.5*wave.x*wave.y;''')
    shade=shade.replace('base=mix(base,quad*.8,line*.65);','base=mix(base,quad*.8,line*.65*(1.-smoothstep(.24,.94,max(width.x,width.y))));')
    return header+chunk(7359,7366)+chunk(7369,7369)+chunk(7415,7415)+chunk(7523,7545)+chunk(7586,7607)+controls+throat+shade+glsl('world.glsl')+glsl('ray.glsl')

