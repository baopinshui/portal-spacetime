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
a=degrees(phi0)
begin,cut,brake,stop=41.,123.,128.,130.
aimX=-1.63; aimZ=6.70; aimY=.43
aimYaw=5.4;aimFov=84.4
height=m['eye'][2]
R=4.65
zoom=3.6
def radius(k):
    return r0+(R-r0)*ease(k,begin,79)

# Camera y is up in the outdoor renderer. Rotate the Cartesian frame at the
# opening, then convert to the outdoor units. Outdoor distance is in local metres, displacement in room metres.
alpha=1440./(cut-begin)**2
turn=degrees(yaw0)-(a-90.)
head=2*turn/begin**2
join=begin*alpha/(alpha-head)
lead=.5*alpha*begin*(join-begin)-turn
v0=R*radians(alpha*(cut-begin))
# Place the midpoint of the two mouths at 1.5 times its former depth from
# the exit plane. Keep the exit velocity tangent and the original brake timing.
previous=json.loads(Path('../chapter-eight-outer/external.json').read_text())
zmid=sum(m['center'][2] for m in previous['cfg']['mouths'])/2
prior_depth=2.*(previous['views'][int(cut)]['camera']['state']['q'][2]-zmid)
dist0=zmid+1.5*prior_depth/zoom
d0=(dist0-aimZ)*zoom
run=brake-cut
slow=stop-brake
acc=2*(d0-v0*(run+.5*slow))/(run*(run+slow))
peak=v0+acc*run
def arc(t):
    return .5*alpha*max(0.,min(cut,t)-begin)**2
def advance(t):
    if t<=cut:return 0.
    if t<brake:
        u=t-cut
        return u*(v0+.5*acc*u)
    if t>=stop:return d0
    # Integrate a fast smooth brake only on [128,130]. No end overshoot.
    x=(stop-t)/(stop-brake)
    return d0-peak*(stop-brake)*x**4*(2.5-3*x+x*x)
def headAngle(t):
    if t<join:return .5*head*t*t
    rem=720.-arc(t)
    if rem>=2*lead:return turn+arc(t)+lead
    # Let the sight line get onto the straight before the camera itself does.
    q=rem/(2*lead)
    return turn+720-2*lead*q**4*(2.5-3*q+q*q)
def path(k):
    sweep=arc(k)
    phi=phi0-radians(sweep)
    r=radius(k)
    eye=[r*cos(phi),r*sin(phi),height]
    yaw=degrees(yaw0)-headAngle(k)
    pitch=(degrees(tilt0)+(-4.5-degrees(tilt0))*ease(k,1,44))*(1-ease(k,100.2,111.8))
    fov=58+35*ease(k,2,53)+9*ease(k,55,109)
    # Wait until the desk is fully behind the camera on the second lap.
    ok=k<101
    theta=radians(720.-sweep)
    x=aimX+(R-r*cos(theta))/zoom
    z=aimZ if k>=stop else dist0+(r*sin(theta)-advance(k))/zoom
    yaw-=aimYaw*ease(k,114,129)
    pan=a-90-720-yaw
    fov+=(aimFov-fov)*ease(k,111.2,122)
    room=dict(m,eye=eye,basis=axes(radians(yaw),radians(pitch)),time=m['time']+(1+k)/60,
      hfov=fov,chair=False,desk=ok,study=[1. if ok else 0.,0.,0.])
    return room,cam(x,aimY,z,pan,pitch,fov,k),sweep
hand=121
def build():
    # Centre frames include a separate 180-degree rear-view test (index 131).
    ext=[path(k)[1] if k>=112 else None for k in range(131)]
    ext.append(cam(aimX,aimY,aimZ,aimYaw+180,0,82,130))
    indices={};frames=[]
    for k in range(hand):
        samples=[]
        taps=1 if k==0 else 9 if k<6 else 15 if k<12 else 23 if k<21 else 33 if k<38 else 43 if k<66 else 55
        for i in range(taps):
            t=k+.295*((i+.5)/taps-.5)
            local,remote,_=path(t)
            if 0<k<44:
                local.update(jitter=[((i*(taps//2)+taps//2)%taps+.5)/taps-.5,((i*7+taps//2)%taps+.5)/taps-.5])
            if k>=101:
                local.update(jitter=[((i*24+27)%55+.5)/55-.5,((i*17+27)%55+.5)/55-.5])
            if k>=112:
                if i%5==0:
                    if i==25:slot=k
                    else:
                        slot=len(ext)
                        ext.append(path(k+.295*((i+2.5)/taps-.5))[1])
                local.update(outside=slot)
            samples.append(local)
        frames.append(samples)
    for k in range(hand,131):
        indices[k]=[k]
        taps=13 if k<129 else 7 if k==129 else 1
        for i in range(taps):
            if i==taps//2:continue
            indices[k].append(len(ext))
            ext.append(path(k+.295*((i+.5)/taps-.5))[1])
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
    # Jitter in both dimensions when the 1080p temporal pass resolves the first pan.
    replace("uniform bool openCut;","uniform bool openCut; uniform vec2 jitter;")
    replace("vec2 xy=(2.*gl_FragCoord.xy-size)/size.y;","vec2 xy=(2.*(gl_FragCoord.xy+jitter)-size)/size.y;")
    replace("float px=2.*focal/size.y*dot(dir,basis[2]);","float px=2.*focal/2160.*dot(dir,basis[2]);")
    replace("gl.uniform1i(gl.getUniformLocation(program,'beyond'),12);","gl.uniform2fv(gl.getUniformLocation(program,'jitter'),params.jitter||[0,0]); gl.uniform1i(gl.getUniformLocation(program,'beyond'),12);")
    # The opening pass begins after the desk has left the frustum. Retain the
    # room's original material functions, compile out all mesh intersections.
    s=s.replace("if(deskOn){","if(false){").replace("if(seatOn){","if(false){")
    s=s.replace("if(study.x>.5){","if(false){").replace("if(deskOn && h.id==FLOOR)","if(false)").replace("if(seatOn && h.id==FLOOR)","if(false)")
    s=s.replace("if(h.id>=DESK)c=shadeDesk","if(false)c=shadeDesk")
    s=s.replace("Hit h=trace(origin,rd);","Hit h=straight(origin,rd,-1.);")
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
    s=s.replace('gl.RGBA8,w,h,9','gl.RGBA8,w,h,55').replace('frames[k].map(o=>o.outside!=null?', 'frames[k].map((o,i)=>o.outside!=null&&i%5===0?')
    s=s.replace("await page.goto(","page.setDefaultNavigationTimeout(120000);await page.goto(")
    s=s.replace("const file=path.join(dir", "if(k<101)throw Error('Use the approved opening frames for 0..100');const file=path.join(dir")
    s=s.replace("      const remote=frames[k]", """      for (const n of new Set(frames[k].map(o=>o.outside).filter(n=>n!=null))){
        const p=path.resolve(process.argv[6]||"beyond",String(n).padStart(3,"0")+".png");
        for(let tries=0;!fs.existsSync(p)&&tries<480;tries++)await new Promise(ok=>setTimeout(ok,500));
      }
      const remote=frames[k]""")
    s=s.replace("if(++count%40===0||count===list.length)", "if(++count)")
    s=s.replace("ctx.drawImage(gl.canvas,0,h*(ss-1),w,h,0,0,w,h);","ctx.drawImage(gl.canvas,0,h*(ss-1),w,h,0,0,w,h); if(gl.isContextLost())throw Error('lost during readback '+k);")
    Path('render.cjs').write_text(s,'utf8')
if __name__=='__main__':build()

