from pathlib import Path
import json,os,sys,math
from functools import lru_cache
import numpy as np
from scipy.interpolate import PchipInterpolator
w=Path(__file__).resolve().parent
old=w.parent/'chapter-seven-roll-limit'
sys.path.insert(0,str(old))
import prepare as prior
base,total,push=prior.base,prior.total,prior.push
cross,camcross=829.5,894.5
oldrows=prior.read(old/'main/frames.json')
epoch=oldrows[0]['uniforms']['uEpochSeconds']['args'][0]
omega=.4/3
A=np.array([-3.,0.,0.]); glue=np.diag([-1.,1.,-1.])
e=prior.ease
def ramp(k,a,b):
    u=np.clip((k-a)/(b-a),0.,1.)
    return ((b-a)*(2.5*u**4-3*u**5+u**6)+max(k-b,0.))/60
def pose(k):
    roll=.25*(epoch+k/60-ramp(k,56,149))
    th=omega*ramp(k,60,154)
    sn,cs=np.sin(th),np.cos(th);sr,cr=np.sin(roll),np.cos(roll)
    Ry=np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]])
    R=Ry@np.array([[cr,-sr,0],[sr,cr,0],[0,0,1.]])
    radial=Ry[:,0];normal=Ry[:,2];spin=omega*e(k,60,154);rollspeed=.25*(1-e(k,56,149))
    return 3*radial,R,-3*spin*normal,R.T@(spin*np.array([0.,1.,0.])+rollspeed*normal),roll,th
def motion(k):
    b,R,v,ang,roll,th=pose(k);d=.01
    q1,q2=pose(k-d),pose(k+d)
    acc=R.T@((q2[2]-q1[2])*(30/d))
    return b,R,v,ang,acc
def uniform_body(k):
    b,R,v,ang,acc=motion(k)
    tangent=np.array([-.8,0,0]);sweep=np.cross(ang,tangent)[2]
    vz=sweep+math.sqrt(sweep**2+1.44**2-2*np.dot(acc,tangent))
    return b+R@tangent, v+vz*R[:,2],R
def probe(k):
    p,v,R=uniform_body(cross)
    return p+v*(k-cross)/60
def unit(v):return v/np.linalg.norm(v)
def axes(f,up=np.array([0.,1.,0.])):
    f=unit(f);r=unit(np.cross(f,up));return np.array([r,np.cross(r,f),f])
def path(ts,ps):return PchipInterpolator(ts,ps,axis=0)
eyein=path([0,34,146,286,475,604,708,810,845],[
 [-3,2.4,10],[-3,2.4,10],[-.78,2.9,10.2],[.06,2.6,9.8],[.5,1.95,8.6],
 [.13,1.65,7.55],[-.84,1.05,4.66],[-1.68,.68,2.028],[-1.77,.61,1.188]])
aim=path([0,62,145,285,495,624,735,830],
 [[-3,.78,3.23],[-2.8,.63,2.3],[-.7,.40,-.05],[-.55,.32,-.35],[-1.40,.17,-.5],[-2.0,.25,-.3],[-2.28,.17,2.25],[-2.2,.04,0]])
def inbound(k):
    eye=eyein(k) if k<=845 else np.array([-1.77,.61,(camcross-k)*.024])
    tgt=aim(min(k,830)); f=unit(tgt-eye); look=unit(np.array([-2.2,.045,(cross-k)*.024])-eye)
    f=unit((1-e(k,718,829))*f+e(k,718,829)*look)
    f0=np.array(oldrows[0]['uniforms']['uCamForward']['args'][0][1:])
    return eye,axes(unit((1-e(k,0,62))*f0+e(k,0,62)*f))
def camera(k):
    if k<camcross:return inbound(k)
    eye0,ax0=inbound(camcross)
    b,R,vel,_,_=motion(camcross); orient=R@glue
    ex=b+orient@(eye0-A);t=(k-camcross)/60
    # Start with the camera's incoming tangent in the moving mouth's frame.
    raw=ex+(vel+orient@np.array([0.,0.,-1.44]))*t
    bnow,_,_,_,_=motion(k)
    p=probe(k)
    follow=e(k,camcross,1150)
    focus=(1-follow)*p+follow*(.56*bnow+.44*p)
    # Swing around the subject at a continuous positive distance. A chord here
    # would drive the camera through the tracer half way through the turn.
    offset=raw-p
    desired=np.array([.05,0.,-1.])
    ang0=math.atan2(offset[0],offset[2]);ang1=math.atan2(desired[0],desired[2])
    delta=math.atan2(math.sin(ang1-ang0),math.cos(ang1-ang0))
    angle=ang0+follow*delta
    distance=(1-follow)*np.hypot(offset[0],offset[2])+follow*9.7
    eye=focus+np.array([distance*math.sin(angle),(1-follow)*offset[1]+follow*3.3,distance*math.cos(angle)])
    fr0=ax0@orient.T;front=unit((1-e(k,camcross,955))*fr0[2]+e(k,camcross,955)*unit(focus+np.array([0.,.08,0.])-eye))
    up=unit((1-follow)*fr0[1]+follow*np.array([0.,1.,0.]))
    return eye,axes(front,up)
def field(k):return e(k,155,216)*(1-e(k,539,610))
def thickness(k):return prior.thickness(k)
def shader():
    s=(old/'main/solid.frag').read_text('utf8')
    def cut(start,end,new):
        nonlocal s
        i=s.index(start);j=s.index(end,i);s=s[:i]+new+'\n'+s[j:]
    gl=(w/'pose.glsl').read_text('utf8')
    cut('PC pmControls(', 'vec4 pmInverse',gl)
    cut('vec4 pmLocate(int', 'vec4 pmCoordinateK','''vec4 pmLocate(int m,vec4 X,out PM P){
        P=pmAt(m,X.x);float tau=X.x-dot(P.F[0].yzw,X.yzw-P.z.yzw);P=pmAt(m,tau);
        return vec4(tau,pmInverse(P,X-P.z).yzw);
    }''')
    cut('  float pmHit(vec3',' struct PG', '''float pmHit(vec3 x,vec3 v,float t,float kt,int m,float cutoff){
        PM P;vec4 loc=pmLocate(m,vec4(t,x),P),K=pmInverse(P,vec4(kt,v));
        vec3 d=K.yzw-cross(P.w,loc.yzw)*K.x;
        float hit=mouthHitLocal(loc.yzw,d,cutoff);
        if(hit<FAR*.5){pmHitEvent=pmLocate(m,vec4(t,x)+hit*vec4(kt,v),pmHitFrame);pmHitK=pmInverse(pmHitFrame,vec4(kt,v));pmHitMouth=m;}
        return hit;
    }''')
    cut('PC pgControlB(', 'PC pgControlA','''PC pgControlB(int pair,float t){PC C=pmControls(1,t);
        C.a.x=-C.a.x;C.ad.x=-C.ad.x;C.w.yz=-C.w.yz;C.wd.yz=-C.wd.yz;return C;}''')
    cut('void pgFlow(int','  void pgHRK','''void pgFlow(int pair,int chart,vec4 z,vec4 p,out vec4 dz,out vec4 dp){pgFlowGeneral(pair,chart,z,p,dz,dp);}''')
    cut('void pmMarkerHit(', 'float scene4', '''void pmMarkerHit(int row,vec4 X,vec4 K,inout float best){
        int m=int(obj(row,13).y+.5);PM P;vec4 loc=pmLocate(m,X,P);
        vec4 dk=pmCoordinateK(P,loc.yzw,K);pmMarkerTail(row,P,vec4(0.,loc.yzw),dk,loc.x,dk.x>0.?1:0,best);
    }''')
    cut('uniform vec4 filmState;', 'void shadeObjectHit(', (w/'volume.glsl').read_text('utf8'))
    s=s.replace('thinRoll(hitMouth','thinFlip(hitMouth').replace('if(filmState.y>0.)sampleLayer(chart,(q+Z.yzw)*.5,dt);','if(filmState.y>0.){sampleLayer(chart,mix(q,Z.yzw,.25),.5*dt);sampleLayer(chart,mix(q,Z.yzw,.75),.5*dt);}')
    return s.replace('FACE_PEAK','13.519213344')
def build():
    cap=w/'capture';cap.mkdir(exist_ok=True)
    src=old/'main'
    for p in src.glob('*.bin'):
        dst=cap/p.name
        if not dst.exists():os.link(p,dst)
    (cap/'solid.frag').write_text(shader(),'utf8')
    (cap/'render.json').write_bytes((src/'render.json').read_bytes())
    frames=prior.read(src/'frames.json')
    p0,vo,ori=uniform_body(cross)
    for k,row in enumerate(frames):
        u=row['uniforms'];b,R,v,ang,acc=motion(k);eye,rest=camera(k)
        def put(name,kind,args):u[name]={'kind':kind,'args':args}
        def vec(n,a):put(n,'uniform'+str(len(a))+'fv',[list(a)])
        def mat(n,a):put(n,'uniformMatrix3fv',[False,a.T.flatten().tolist()])
        mat('filmR',R);vec('filmB',b);vec('filmV',v);vec('filmW',ang);vec('filmA',acc)
        d=.025
        for name,i in [('filmJ',4),('filmWd',3)]:
            val=(motion(k+d)[i]-motion(k-d)[i])*30/d
            if i==4:val+=np.cross(ang,acc)
            vec(name,val)
        vec('filmState',[prior.material(k),field(k),(cross-k)*.024,(k-cross)/60])
        vec('filmOut',p0+vo*(k-cross)/60);vec('filmOutV',vo);mat('filmOutR',ori@glue)
        vec('filmColorData',[math.cos(pose(k)[4]),math.sin(pose(k)[4])])
        put('uExposure','uniform1f',[1.1*(1-.90*field(k))])
        vec('uCamQ',eye);mat('uCamRest',rest.T)
        for n,a in zip(['uCamRight','uCamUp','uCamForward'],rest):vec(n,[0,*a])
        put('uEpochSeconds','uniform1f',[epoch+k/60])
    prior.write(cap/'frames.json',frames)
if __name__=='__main__':build()
