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
begin,mark=41.,101.
start=134317
original=Path("../chapter-eight-inward")
aimX=-1.63; aimZ=6.70; aimY=.43
aimYaw=5.4;aimFov=84.4
height=m['eye'][2]
R=4.65
zoom=3.6
def radius(k):
    return r0+(R-r0)*ease(k,begin,79)

# Coordinates in the plane: x is radial at the mouth, y is forward.
# A shorter turn rolls the circular curvature off to zero BEFORE the opening.
theta0=radians(95.)
length=5.40
b=length/(R*theta0)
def remaining(u):
    return theta0*(1-u)**2*(1+(2-b)*u+(3-2*b)*u*u+1.8*u**3)
nodes,weights=np.polynomial.legendre.leggauss(16)
def bend(u):
    angles=remaining((nodes+1)*(.5*u))
    return (R*cos(theta0)+.5*length*u*(weights@np.sin(angles)),
            -R*sin(theta0)+.5*length*u*(weights@np.cos(angles)))
exitX,endY=bend(1.)
# The motion up to the marked instant is the approved shot. At that
# instant the left edge of the opening projects onto the green panel.
alpha=0.2117228097399734
omega0=alpha*(mark-begin)
v0=R*radians(omega0)
markedAngle=.5*omega0*(mark-begin)
gap=104.2
endAngle=markedAngle+gap
exitPhi=phi0-radians(endAngle)
s0=R*radians(endAngle-degrees(theta0))
s1=s0+length
trip=s1-endY
cut=mark+(trip-R*radians(markedAngle))/v0
turn=degrees(yaw0)-(a-90.)
head=2*turn/begin**2
lead=57.
omega=head*begin
power=omega**2/(omega**2-lead*(alpha-head))
duration=lead*power/omega

# Orient the outdoor world once, so the gate composition is unchanged
# as the view finishes its rotation independently of the straight-line run.
ang=radians(aimYaw)
F=np.array([sin(ang),-cos(ang)])
right=np.array([cos(ang),sin(ang)])
aim=np.array([aimX,aimZ])
prior=json.loads((original/'external.json').read_text())
center=np.mean([np.array(m['center'])[[0,2]] for m in prior['cfg']['mouths']],axis=0)
depth=zoom*((center-np.array(prior['views'][123]['camera']['state']['q'])[[0,2]])@F)
d0=depth-zoom*((center-aim)@F)
# Keep the instantaneous speed right through the straight. The integral
# of the two-frame brake is one frame of travel at the incoming speed.
stop=cut+d0/v0+1.
brake=stop-2.
hold=ceil(stop)
def arc(t):
    if t<=mark:return .5*alpha*max(0.,t-begin)**2
    return markedAngle+omega0*(t-mark)
def travel(t):
    return R*radians(arc(t))
def xy(t):
    if t>=stop:return exitX,d0
    if t>brake:
        x=(stop-t)/(stop-brake)
        return exitX,d0-v0*(stop-brake)*x**4*(2.5-3*x+x*x)
    v=travel(t)
    if v<s0:
        theta=radians(endAngle-arc(t))
        return radius(t)*cos(theta),-radius(t)*sin(theta)
    if v<s1:return bend((v-s0)/length)
    return exitX,v-trip
# Preserve the exact yaw at the green wall. Match angle, angular velocity and
# acceleration on both sides, then ease into the sight line of the two gates.
panStart=91.
panEnd=116.
wMark=9.6
aMark=-1.12
def headAngle(t):
    if t<begin:return .5*head*t*t
    if t<mark:
        lag=lead*(1.-max(0.,1.-(t-begin)/duration)**power)
        base=turn+arc(t)+lag
        if t<=panStart:return base
        n=mark-panStart
        u=(t-panStart)/n
        return base+u**3*((wMark-omega0)*n*(u-1)*(4-3*u)+.5*(aMark-alpha)*n*n*(1-u)**2)
    if t>=panEnd:return turn+endAngle
    n=panEnd-mark
    u=(t-mark)/n
    delta=gap-lead
    slope=3*delta-n*wMark
    curve=3*(slope-delta)-.5*aMark*n*n
    return turn+endAngle-(1-u)**3*(delta+u*(slope+curve*u))
def path(k):
    u,v=xy(k)
    eye=[u*cos(exitPhi)+v*sin(exitPhi),u*sin(exitPhi)-v*cos(exitPhi),height]
    yaw=degrees(yaw0)-headAngle(k)
    pitch=(degrees(tilt0)+(-4.5-degrees(tilt0))*ease(k,1,44))*(1-ease(k,100.2,107.))
    fov=58+35*ease(k,2,53)+9*ease(k,55,109)
    ok=k<109
    x,z=aim+((exitX-u)*right+(v-d0)*F)/zoom
    pan=aimYaw+(headAngle(k)-turn-endAngle)
    fov+=(aimFov-fov)*ease(k,101.,113.)
    room=dict(m,eye=eye,basis=axes(radians(yaw),radians(pitch)),time=m['time']+(1+k)/60,
      hfov=fov,chair=False,desk=ok,study=[1. if ok else 0.,0.,0.])
    return room,cam(x,aimY,z,pan,pitch,fov,k),arc(k)
opening=95
hand=106
def build():
    # Centre frames include a separate 180-degree rear-view test (index hold+1).
    ext=[path(k)[1] if k>=opening else None for k in range(hold+1)]
    ext.append(cam(aimX,aimY,aimZ,aimYaw+180,0,82,hold))
    indices={};frames=[]
    for k in range(hand):
        samples=[]
        taps=1 if k==0 else 9 if k<6 else 15 if k<12 else 23 if k<21 else 33 if k<38 else 43 if k<66 else 55
        for i in range(taps):
            t=k+.295*((i+.5)/taps-.5)
            local,remote,_=path(t)
            if 0<k<44:
                local.update(jitter=[((i*(taps//2)+taps//2)%taps+.5)/taps-.5,((i*7+taps//2)%taps+.5)/taps-.5])
            if k>=opening:
                if i%5==0:
                    if i==25:slot=k
                    else:
                        slot=len(ext)
                        ext.append(path(k+.295*((i+2.5)/taps-.5))[1])
                local.update(outside=slot)
            samples.append(local)
        frames.append(samples)
    for k in range(hand,hold+1):
        indices[k]=[k]
        taps=13 if k<hold-1 else 7 if k==hold-1 else 1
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
    rad=f'vec2({cos(exitPhi):.12f},{sin(exitPhi):.12f})'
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
    s=s.replace("ctx.drawImage(gl.canvas,0,h*(ss-1),w,h,0,0,w,h);","ctx.drawImage(gl.canvas,0,h*(ss-1),w,h,0,0,w,h); if(gl.isContextLost())throw Error('lost during readback '+k);")
    Path('render.cjs').write_text(s,'utf8')
if __name__=='__main__':build()

