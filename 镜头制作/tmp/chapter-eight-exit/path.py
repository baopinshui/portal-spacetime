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
a=degrees(phi0);cut=224
R=4.35
rScale=.94
rise0=4.22
aimX=-1.45
aimZ=8.95
aimY=3.55
aimYaw=4.2
aimPitch=-20.
aimFov=69.
# Integral of the quintic velocity ramp.
def run(k,a,b):
    t=min(1.,max(0.,(k-a)/(b-a)))
    return (b-a)*t**4*(2.5-3*t+t*t)+max(0,k-b)
rate=720/run(cut,7,47)
v=rScale*R*radians(rate)
zend=aimZ+v*((251+264)*.5-cut)
def path(k):
    sweep=run(min(k,cut),7,47)*rate
    phi=phi0-radians(sweep)
    r=r0+(3.36-r0)*ease(k,14,66)+(R-3.36)*ease(k,146,212)
    z=m['eye'][2]-.65*ease(k,9,80)+.55*ease(k,80,145)+(rise0-m['eye'][2]+.10)*ease(k,145,224)
    e=[r*cos(phi),r*sin(phi),z]
    speed=ease(k,0,43)
    lookahead=44*speed
    # As the last arc ends, the camera looks along the straight track beyond the cut.
    toExit=720-sweep
    yaw=degrees(yaw0)+(a-90-degrees(yaw0))*speed-sweep-lookahead
    if k>=cut-88/rate:
        yaw=a-90-720+rate*run(cut-k,0,88/rate)
    pitch=degrees(tilt0)+(-3.-degrees(tilt0))*ease(k,1,44)+3.*ease(k,70,144)-3.*ease(k,150,215)
    fov=58+52*ease(k,3,50)-13*ease(k,174,224)
    ok=k<141
    room=dict(m,eye=e,basis=axes(radians(yaw),radians(pitch)),time=m['time']+(1+k)/60,
      hfov=fov,chair=False,desk=ok,study=[1. if ok else 0.,0.,0.])
    theta=radians(toExit)
    x=aimX+rScale*(R-r*cos(theta))
    y=z*rScale-3.5
    dist=zend+rScale*r*sin(theta)
    pan=a-90-720-yaw
    if k>=cut:
        stop=k-cut-run(k,251,264)
        dist=zend-v*stop
        u=ease(k,cut,264)
        x=aimX;y+=(aimY-y)*u
        pan=aimYaw*u; pitch+=(aimPitch-pitch)*u;fov+=(aimFov-fov)*u
    return room,cam(x,y,dist,pan,pitch,fov,k),sweep
def build(scout):
    ext=[None]*266
    indices={}
    frames=[]
    for k in range(215):
        count=1 if scout or k==0 else 3 if k<17 else 7 if k<192 else 5
        samples=[]
        for i in range(count):
            t=k+.40*((i+.5)/count-.5)
            local,remote,_=path(t)
            if k>=177:
                slot=k if scout else len(ext)
                if scout:ext[slot]=remote
                else:ext.append(remote)
                local.update(outside=slot)
            samples.append(local)
        frames.append(samples)
    for k in range(215,265):
        ext[k]=path(k)[1]
        indices[k]=[k]
        if not scout and k<264:
            for dt in [-.14,.14]:
                indices[k].append(len(ext))
                ext.append(path(k+dt)[1])
    Path('resolve.json').write_text(json.dumps(indices))
    ext[265]=cam(aimX,aimY,aimZ,aimYaw+180,-7,82,265)
    print('exposures',len(ext),'v',v,'end',path(264)[1])
    save(ext)
    Path('samples.json').write_text(json.dumps(frames))
    make_scene()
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
    Path('render.cjs').write_text(s,'utf8')
if __name__=='__main__':build('scout' in sys.argv)
