from pathlib import Path
import json,math,re
import numpy as np
from scipy.spatial.transform import Rotation
from numba import njit

w=Path(__file__).resolve().parent
root=w.parents[1];old=w.parent/'chapter-six-matched-flip'
start,split,end=99299,99603,99946
name='第六节_复合运动的有限厚度门.mp4'
cuts=[(start,end,name)]
checks=[-1,0,10,35,65,90,140,215,303,304,375,450,525,600,646]

def phase(u):
    # Common smooth clock drive. Its derivative and acceleration vanish at
    # rest, and three separate angular rates multiply the resulting time.
    ramp,brake=5.5,88.
    def primitive(t):
        x=np.clip(t/ramp,0.,1.)
        return ramp*x**4*(2.5-3*x+x*x)+max(0.,t-ramp)
    def speed(t):
        x=np.clip(t/ramp,0.,1.)
        return x**3*(10-15*x+6*x*x)
    def accel(t):
        x=np.clip(t/ramp,0.,1.)
        return 30*x*x*(1-x)**2/ramp
    return primitive(u)-primitive(u-brake),speed(u)-speed(u-brake),accel(u)-accel(u-brake)

def frame_and_controls(spec,u,velocity_correction=None):
    s,ds,dds=phase(u)
    k,f,r=[spec[n] for n in ('orbit','flip','roll')]
    er=np.array(spec['radial']);er/=np.linalg.norm(er)
    et=np.cross([0,1,0],er);radius=spec['radius']
    radial=er*np.cos(k*s)+et*np.sin(k*s)
    tangent=-er*np.sin(k*s)+et*np.cos(k*s)
    # Proper velocity and its derivative in laboratory spatial coordinates.
    v=radius*k*ds*tangent
    dv=radius*k*(dds*tangent-k*ds**2*radial)
    if velocity_correction is not None:v+=velocity_correction
    gamma=np.sqrt(1+v@v);dg=v@dv/gamma
    basis=np.array(spec['basis']).T
    axis=basis[:,1]
    rotation=Rotation.from_rotvec(axis*(f*s)).as_matrix()@basis@Rotation.from_rotvec([0,0,r*s]).as_matrix()
    omega=(axis*f+rotation[:,2]*r)*ds
    dR=np.cross(omega,rotation.T).T
    vt=v@rotation
    dvt=dv@rotation+v@dR
    space=rotation+np.outer(v,vt)/(1+gamma)
    dspace=dR+(np.outer(dv,vt)+np.outer(v,dvt))/(1+gamma)-np.outer(v,vt)*dg/(1+gamma)**2
    a=space.T@dv-vt*dg
    spin=space.T@dspace-np.outer(vt,dvt)
    F=np.zeros((4,4));F[0,0]=gamma;F[1:,0]=v;F[0,1:]=vt;F[1:,1:]=space
    return F,np.r_[a,spin[2,1],spin[0,2],spin[1,0]],radius*(radial-er)

@njit
def generator(c):
    a,b,d,x,y,z=c
    return np.array([[0.,a,b,d],[a,0.,-z,y],[b,z,0.,-x],[d,-y,x,0.]])

@njit
def segment(left,right,h):
    # The native authoring keys interpolate their six body controls with a
    # quintic. Integrate that same Lorentz generator in the initial frame.
    n=32;dt=h/n;F=np.eye(4);dz=np.zeros(4);A=generator(left);delta=generator(right)-A
    for i in range(n):
        u=i/n;m=(i+.5)/n;v=(i+1)/n
        g0=A+delta*(u**3*(10-15*u+6*u*u))
        gm=A+delta*(m**3*(10-15*m+6*m*m))
        g1=A+delta*(v**3*(10-15*v+6*v*v))
        k1=F@g0;F2=F+dt*.5*k1;k2=F2@gm;F3=F+dt*.5*k2;k3=F3@gm;F4=F+dt*k3;k4=F4@g1
        dz+=dt/6*(F[:,0]+2*F2[:,0]+2*F3[:,0]+F4[:,0])
        F+=dt/6*(k1+2*k2+2*k3+k4)
    return F,dz

def motion_keys(spec):
    # Fit samples of the continuous solution to the renderer's native key
    # interpolation; matching boosts prevents accumulated drift off the circle.
    h=1.1;F,left,desired=frame_and_controls(spec,0);values=[left]
    position=desired.copy()
    for j in range(1,86):
        target,right,desired=frame_and_controls(spec,j*h,.65*(desired-position))
        relative=np.linalg.solve(F,target)
        for _ in range(16):
            increment,displacement=segment(left,right,h)
            err=np.linalg.solve(increment,relative)
            angular=.5*(err-err.T)
            residual=np.r_[err[1:,0],angular[3,2],angular[1,3],angular[2,1]]
            if np.linalg.norm(residual)<1e-12:break
            right+=2/h*residual
        assert np.linalg.norm(residual)<1e-10
        position+=(F@displacement)[1:]
        values.append(right);left=right;F=target
    # Post-roll carries the mouths gently upward after the recorded interval.
    values.extend([np.r_[F[2,1:]*.008,np.zeros(3)],np.zeros(6)])
    return [dict(tau=spec['tau']+i*h,a=v[:3].tolist(),omega=v[3:].tolist()) for i,v in enumerate(values)]

if __name__=='__main__':
    payload=json.loads((w/'base.json').read_text('utf8'))
    for m,spec in zip(payload['cfg']['mouths'],payload['specs']):
        t0=spec['tau']
        keys=[k for k in m['motion']['keys'] if k['tau']<t0-1.05]
        # The matching tail was at rest. Retain the original last stop key
        # and all the earlier motion that backward-traced light can reach.
        keys.extend(motion_keys(spec))
        m['motion']['keys']=keys
    (w/'input.json').write_text(json.dumps(payload,ensure_ascii=False),'utf8')
    html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
    entry='syncParameters();syncCameraUI();initialize();'
    shot=(w/'shot.js').read_text('utf8').replace('/* CONFIG */',json.dumps(payload,ensure_ascii=False))
    assert html.count(entry)==1
    (w/'scene.html').write_text(html.replace(entry,'(()=>{'+shot+'})();\n'+entry),'utf8')
    script=(old/'render.cjs').read_text('utf8').replace('beginMatched(', 'beginCompound(').replace('matchedFrame(','compoundFrame(').replace('range(0,1945)','range(0,647)')
    (w/'render.cjs').write_text(script,'utf8')
    (w/'encode.py').write_text((old/'encode.py').read_text('utf8').replace("w/'delivery'","w/'master'").replace("w/'delivery/f%04d.jpg'","w/'master/f%04d.jpg'"),'utf8')
    (w/'program').mkdir(exist_ok=True)
    proof=(old/'proof.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    (w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),proof),'utf-8-sig')
    install=(old/'install.jsx').read_text('utf-8-sig').replace(old.name,w.name).replace('start=97354,split=98492,end=99299','start=99299,end=99946')
    install=re.sub(r'var table=\[.*?;',f'var table=[[0,start,end,"{name}"]];',install)
    install=install.replace('at(0,96985)','at(0,98492)').replace('第六节_沿法向远离并回望B门.mp4','第六节_薄门的纯法向平动加速_修正求交.mp4').replace("+' '+split","")
    (w/'install.jsx').write_text(install,'utf-8-sig')
