from pathlib import Path
import sys,json
import numpy as np
from math import *
from outside import *
prev=Path('../chapter-eight-weyl-flat')
sys.path.insert(0,str(prev))
from camera import view,ease
from layout import axes
m=view(963)
r0=hypot(*m['eye'][:2]);phi0=atan2(m['eye'][1],m['eye'][0])
yaw0=atan2(m['basis'][7],m['basis'][6]);tilt0=asin(m['basis'][8])
a=degrees(phi0); cut=124
aimX=-1.45; aimZ=8.95; aimY=3.55
aimYaw=4.2;aimPitch=-20.;aimFov=69.
height=m['eye'][2]
rScale=(aimY+3.5)/height
def run(k,a,b):
    t=min(1.,max(0.,(k-a)/(b-a)))
    return (b-a)*t**4*(2.5-3*t+t*t)+max(0,k-b)
# Solve the two arc areas for angle and maintain angular velocity and acceleration at joins.
v1=(99*58+27*9)/(38*58+27)
acc=(9-v1)/58
firstArea=18*v1/2-27*acc
cruise=6.64
a76=.008
delta=cruise-v1-a76*58
expo=delta/(cruise-29*a76-(360-firstArea)/58)-1
gain=4*(360/48-cruise-a76*24)
R=4.23
def arc(k):
    if k<18:
        u=k/18
        return 18*(v1*u**3*(1-u/2)+18*acc*u**3*(u/4-1/3))
    if k<76:
        h=76-k
        return 360-cruise*h+.5*a76*h*h+delta*h*(h/58)**expo/(expo+1)
    t=k-76
    return 360+cruise*t+.5*a76*t*t+gain*.25*t*(t/48)**3
peak=rScale*R*radians(cruise+a76*48+gain)
dist0=aimZ+3*peak
def distance(k):
    return aimZ+peak*run(130-k,0,6)
def path(k):
    sweep=arc(min(k,cut))
    phi=phi0-radians(sweep)
    r=r0+(R-r0)*ease(k,76,112)
    e=[r*cos(phi),r*sin(phi),height]
    speed=ease(k,0,18)
    yaw=degrees(yaw0)+(a-90-degrees(yaw0)-44)*speed-sweep
    rem=720-sweep
    if rem<88:yaw=a-90-720+run(rem,0,88)
    pitch=degrees(tilt0)+(-3.7-degrees(tilt0))*ease(k,0,18)
    fov=58+46*ease(k,0,19)+9*ease(k,19,103)
    ok=k<89
    theta=radians(rem)
    x=aimX+rScale*(R-r*cos(theta))
    dist=dist0+rScale*r*sin(theta) if k<cut else distance(k)
    u=ease(k,111,130)
    fov+=(aimFov-fov)*ease(k,112,130)
    pitch+=(aimPitch-pitch)*(.40*u+.60*ease(k,117,130))
    yaw-=aimYaw*u
    pan=a-90-720-yaw
    room=dict(m,eye=e,basis=axes(radians(yaw),radians(pitch)),time=m['time']+(1+k)/60,
      hfov=fov,chair=False,desk=ok,study=[1. if ok else 0.,0.,0.])
    return room,cam(x,aimY,dist,pan,pitch,fov,k),sweep
hand=121
def build():
    # Centre frames include a separate 180-degree rear-view test (index 131).
    ext=[path(k)[1] if k>=101 else None for k in range(131)]
    ext.append(cam(aimX,aimY,aimZ,aimYaw+180,-7,82,130))
    indices={};frames=[]
    for k in range(hand):
        samples=[]
        taps=1 if k==0 else 7 if k<3 else 29 if k<6 else 49 if k<22 else 31 if k<60 else 49 if k<101 else 45
        for i in range(taps):
            t=k+.255*((i+.5)/taps-.5)
            local,remote,_=path(t)
            if k>=101:
                if i%5==0:
                    if i==20:slot=k
                    else:
                        slot=len(ext)
                        ext.append(path(k+.255*((i+2.5)/taps-.5))[1])
                local.update(outside=slot)
            samples.append(local)
        frames.append(samples)
    for k in range(hand,131):
        indices[k]=[k]
        taps=5 if k<117 else 9 if k<122 else 13 if k<129 else 3 if k==129 else 1
        for i in range(taps):
            if i==taps//2:continue
            indices[k].append(len(ext))
            ext.append(path(k+.255*((i+.5)/taps-.5))[1])
    Path('resolve.json').write_text(json.dumps(indices))
    save(ext)
    Path('samples.json').write_text(json.dumps(frames))
    make_scene()
    print(len(ext))
def make_scene():
    s=(prev/'take.html').read_text('utf8')
    def replace(x,y):
        nonlocal s
        assert s.count(x)==1,x
        s=s.replace(x,y)
    replace('uniform vec3 study;','uniform vec3 study;\nuniform sampler2D beyond;\nuniform bool openCut;')
    rad=f'vec2({cos(phi0):.12f},{sin(phi0):.12f})'
    replace(' color=vec4(c+.012*(grain-.5),1.);',''' color=vec4(c+.012*(grain-.5),1.);
 // Radial cross section, tested against the nearest actual room surface.
 if(openCut){
    vec2 away='''+rad+''';
    vec2 forward=vec2(away.y,-away.x);
    float vx=dot(dir.xy,forward);
    if(vx>0.){
        float d=-dot(eye.xy,forward)/vx;
        vec3 p=eye+d*dir;
        float x=dot(p.xy,away);
        if(d>0. && d<length(h.p-eye) && x>1. && x<9. && p.z>0. && p.z<8.){
           color=textureLod(beyond,vec2(gl_FragCoord.x/size.x,1.-gl_FragCoord.y/size.y),0.);
        }
    }
 }''')
    replace('gl.uniform3fv(gl.getUniformLocation(program,"study"),params.study);','''gl.uniform3fv(gl.getUniformLocation(program,"study"),params.study);
 gl.uniform1i(gl.getUniformLocation(program,'beyond'),12);
 gl.uniform1i(gl.getUniformLocation(program,'openCut'),params.outside==null?0:1);
 ''')
    replace('     vec3 radial=normalize(vec3(local.x,0.,local.z));',"""
     // A portal cannot replace the first hit if the pillar (or desk lamp) is nearer.
     Hit foreground=trace(eye,dir);
     if(length(foreground.p-eye)<t)continue;
     vec3 radial=normalize(vec3(local.x,0.,local.z));""")
    Path('room.html').write_text(s,'utf8')
    s=(prev/'render.cjs').read_text('utf-8-sig')
    s=s.replace("dir.includes('paper')?'../chapter-eight-spacelike/take.html':'take.html'","'room.html'")
    s=s.replace("const data=await page.evaluate(({k,width,ss,samples})=>{",'''const remote=frames[k].map(o=>o.outside!=null?'data:image/png;base64,'+fs.readFileSync(path.resolve(process.argv[6]||"beyond",String(o.outside).padStart(3,"0")+".png")).toString("base64"):null);
      const data=await page.evaluate(async ({k,width,ss,samples,remote})=>{''')
    s=s.replace('WeylRoom.frame(k,w*ss,', '''if(!window.sceneTex||remote[i]){
            const a=gl.getParameter(gl.ACTIVE_TEXTURE);gl.activeTexture(gl.TEXTURE12);
            window.sceneTex??=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,window.sceneTex);
            gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
            gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
            gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
            gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
            if(remote[i]){
              const img=new Image();img.src=remote[i];await img.decode();
              gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
            }else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([0,0,0,255]));
            gl.activeTexture(a);
          }
          WeylRoom.frame(k,w*ss,''').replace('{k,width,ss,samples:frames[k]}','{k,width,ss,samples:frames[k],remote}')
    s=s.replace('gl.RGBA8,w,h,9','gl.RGBA8,w,h,49').replace('frames[k].map(o=>o.outside!=null?', 'frames[k].map((o,i)=>o.outside!=null&&i%5===0?')
    Path('render.cjs').write_text(s,'utf8')
if __name__=='__main__':build()
