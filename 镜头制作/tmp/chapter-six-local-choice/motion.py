from pathlib import Path
import sys, json, re
import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.optimize import root as solve

w=Path(__file__).resolve().parent
old=w.parent/'chapter-six-compound-motion'
root=w.parents[1]
sys.path.insert(0,str(old))
import build as prior
start,clear,near,end=99946,102642,102919,103236
payload=json.loads((old/'input.json').read_text('utf8'))
last=json.loads((old/'master/scene.json').read_text('utf8'))['samples'][-1]
braking_time=198.
phase_src=(old/'build.py').read_text('utf8')
exec(phase_src[phase_src.index('def phase('):phase_src.index('def frame_and_controls')].replace('88.','braking_time'),globals())
prior.phase=phase
targets=[]
for i,(m,spec) in enumerate(zip(payload['cfg']['mouths'],payload['specs'])):
    # Continue the exact original acceleration/rotation prescription, then brake on the circle.
    calc=prior.frame_and_controls
    h=1.1
    F,left,desired=calc(spec,0);values=[left];position=desired.copy()
    targetBasis=np.array(m['basis']).T
    paused=calc(spec,205)[0][1:,1:]
    turn=R.from_matrix(paused.T@targetBasis).as_rotvec()
    terminal=np.array([0.,0.,0.,0.,.156 if i==0 else 0.,0.]);lock=206 if i==0 else 201
    for j in range(1,242):
        u=j*h
        if j>=lock:
            if j==lock:
                # Solve across two intervals, specifying both the terminal tetrad AND the
                # terminal controls. This avoids alternating keys between stationary samples.
                t=(j+1)*h;angle=terminal[4]*max(0.,t-223.5)
                dest=np.eye(4);dest[1:,1:]=targetBasis@R.from_rotvec([0,angle,0]).as_matrix()
                def error(mid):
                    q,_=prior.segment(left,mid,h);r,_=prior.segment(mid,terminal,h)
                    e=np.linalg.solve(F@q@r,dest);a=.5*(e-e.T)
                    return np.r_[e[1:,0],a[3,2],a[1,3],a[2,1]]
                mid=solve(error,terminal).x;assert np.linalg.norm(error(mid))<1e-10
                right=mid
            else:right=terminal.copy()
            inc,dis=prior.segment(left,right,h);position+=(F@dis)[1:];F=F@inc
            values.append(right);left=right;continue
        target,right,loc=calc(spec,u,.65*(desired-position))
        if u>205:
            s=np.clip((u-205)/17,0.,1.); a=s**3*(10+s*(-15+6*s))
            spin=max(0.,u-221)
            f=np.clip(spin/5,0.,1.)
            angle=(5*f**4*(2.5+f*(-3+f))+max(0.,spin-5))*(.156 if i==0 else 0.)
            rot=paused@R.from_rotvec(turn*a).as_matrix()@R.from_rotvec([0,angle,0]).as_matrix()
            target=np.eye(4);target[1:,1:]=rot
            right=np.r_[np.zeros(3),turn*30*s*s*(1-s)**2/17+[0,(.156 if i==0 else 0.)*f**3*(10+f*(-15+6*f)),0]]
        relative=np.linalg.solve(F,target)
        for _ in range(20):
            inc,dis=prior.segment(left,right,h);err=np.linalg.solve(inc,relative);ang=.5*(err-err.T)
            residual=np.r_[err[1:,0],ang[3,2],ang[1,3],ang[2,1]]
            if np.linalg.norm(residual)<2e-12:break
            right+=2/h*residual
        assert np.linalg.norm(residual)<1e-10
        position+=(F@dis)[1:];desired=loc;values.append(right);left=right;F=target
    targets.append((np.array(spec['location'])+position).tolist())
    values.extend([np.r_[F[2,1:]*.012,np.zeros(3)],np.zeros(6)])
    ks=[dict(tau=spec['tau']+j*h,a=v[:3].tolist(),omega=v[3:].tolist()) for j,v in enumerate(values)]
    m['motion']['keys']=[k for k in m['motion']['keys'] if k['tau']<spec['tau']-1.05]+ks

payload['last']=last
payload['targets']=targets
src=(old/'shot.js').read_text('utf8').replace('{cfg,previous,specs}','{cfg,last,specs,targets}')
src=src.replace('return previous.T+.043*(k+1)+.075*area(k+1,0,95);','return last.T+.118*(k+1)-.069*area(k+1,0,90);')
src=src.replace('const aperture=k=>.3*ease(k,1,62);','const aperture=k=>.3;').replace('cfg.params={R:2,a:0,h:0};','cfg.params={R:2,a:.3,h:.6/Math.PI};')
a=src.index('    const q=mix(previous');b=src.index('    camera.reset',a)
src=src[:a]+'''    const t=ease(k,2696,3060), ctr=targets[0];
    const theta=.59-.00155*area(k,2910,3040);
    const arc=add(ctr,[7.3*Math.sin(theta),2.85,7.3*Math.cos(theta)]);
    const q=mix(last.q,arc,t),aim=mix(last.aim,add(ctr,[0,.15,0]),t);
'''+src[b:]
src=src.replace('[-1,0,35,62,140,215,303,375,450,525,600,646]','[-1,0,42,395,608,820,1072,1732,2101,2696,2870,2973,3110,3289]')
src=src.replace('/* CONFIG */',json.dumps(payload,ensure_ascii=False))
html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig');entry='syncParameters();syncCameraUI();initialize();'
(w/'scene.html').write_text(html.replace(entry,'(()=>{'+src+'})();\n'+entry),'utf8')
driver=(old/'render.cjs').read_text('utf8').replace('range(0,647)','range(0,3290)').replace("const frames=option?", """let frames=option?""").replace('for(const i of frames)',"""if(mode==='blur')frames=frames.filter(i=>i>=42&&i<2696);
if(mode==='full')frames=frames.filter(i=>i<43||i>=2694);
for(const i of frames)""")
(w/'render.cjs').write_text(driver,'utf8')
print('terminal centers',targets)

