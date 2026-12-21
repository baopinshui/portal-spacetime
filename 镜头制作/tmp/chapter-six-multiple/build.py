import json, math, os, re
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
w=Path(__file__).resolve().parent
root=w.parents[1];prior=w.parent/'chapter-six-light-approach'
cache=Path(os.environ['TEMP'])/'portal-ch6-light-approach'
old=json.loads((cache/'route.json').read_text('utf8'));p0=old['frames'][-1]
hist=json.loads((root/'proper-portal/scene4-repro.json').read_text('utf8'))
rays=json.loads((w/'rays.json').read_text());cam=hist['camera']
def ease(k,a,b):
    u=min(1,max(0,(k-a)/(b-a)));return u**3*(10+u*(-15+6*u))
def integral(k,a,b):
    u=min(1,max(0,(k-a)/(b-a)));return (b-a)*u**4*(2.5-3*u+u*u)+max(0,k-b)
target=rays['phi']+4*math.pi
dt=(target-p0['phi']-.15*3/2)/.16
t0=p0['T'];end=t0+dt;offset=end-rays['T']
def elapsed(k,peak):
    v0=.055/60;tail=.014;last=.000035
    return v0*k+(peak-v0)*integral(k,0,39)+(tail-peak)*integral(k,99,162)+(last-tail)*integral(k,379,430)
peak=(dt-elapsed(450,0))/(elapsed(450,1)-elapsed(450,0))
cfg=old['cfg'];m=cfg['mouths'][0];cfg['params']={'R':2,'a':.04,'h':.08/math.pi}
keys=[k for k in m['motion']['keys'] if k['tau']<t0]
m['motion']['keys']=keys+[{'tau':t,'omega':[0,v,0],'a':[0,0,0]} for t,v in [(t0,.31),(t0+3,.16),(end+25,.16)]]
steady=json.loads(json.dumps(hist['mouths'][0]))
for k in steady['motion']['keys']:k['tau']+=offset
steady['motion']['reference']+=offset
def unit(v):return v/np.linalg.norm(v)
f=np.array(p0['f']);r=unit(np.cross(f,[0,1,0]));basis0=np.array([r,np.cross(r,f),-f]).T
E=np.array(cam['E'])[:,1:];basis1=np.array([E[0],E[1],-E[2]]).T
turn=Slerp([0,1],Rotation.from_matrix([basis0,basis1]))
mpos=np.array(m['center']);q0=np.array(p0['eye'])-mpos;q1=np.array(rays['eye'])-mpos
az0,az1=[math.atan2(q[2],q[0]) for q in (q0,q1)]
r0,r1=[np.linalg.norm(q[[0,2]]) for q in (q0,q1)]
frames=[]
for k in range(451):
    tm=elapsed(k,peak);phi=p0['phi']+.31*tm-.15*integral(tm,0,3)
    u=ease(k,36,154);rho=r0+(r1-r0)*u+.46*ease(k,0,43)*(1-ease(k,103,153))
    az=az0+(az1-az0)*u;eye=mpos+[rho*math.cos(az),q0[1]+u*(q1[1]-q0[1]),rho*math.sin(az)]
    rot=turn(ease(k,14,151)).as_matrix();a=.04*(1-ease(k,12,94))
    x=(eye-mpos);localX=x[0]*math.cos(phi)-x[2]*math.sin(phi);localZ=x[0]*math.sin(phi)+x[2]*math.cos(phi)
    gap=math.hypot(max(0,math.hypot(localX,x[1])-2),localZ)-a
    fog=ease(k,9,118)
    frames.append(dict(T=t0+tm,sourceT=t0+tm-offset,phi=phi,a=a,eye=eye.tolist(),f=(-rot[:,2]).tolist(),up=rot[:,1].tolist(),
                       fov=62+48*ease(k,13,155)-30*ease(k,255,380),fogDistance=170/fog if fog else 0,gap=gap))
assert min(p['gap'] for p in frames)>0,[(i,p['gap']) for i,p in enumerate(frames) if p['gap']<=0][:12]
assert abs(frames[-1]['phi']-target)<1e-10
route=dict(cfg=cfg,steady=steady,frames=frames,offset=offset)
(w/'route.json').write_text(json.dumps(route,separators=(',',':')),'utf8')
src=(w.parent/'chapter-six-axis-flight/scene.html').read_text('utf8')
i=src.index('(()=>{window.beginWait=');j=src.index('syncParameters();syncCameraUI();initialize();',i)
left=(w/'left.js').read_text('utf8').replace('ROUTE_DATA',json.dumps(route,separators=(',',':')))
src=src[:i]+'(()=>{'+left+'})();\n'+src[j:]
(w/'scene.html').write_text(src,'utf8')
cuts=[[85479,85796,'第六节_薄门多次反射_相机到位.mp4'],[85796,85930,'第六节_薄门一至六次反射.mp4']]
(w/'cuts.json').write_text(json.dumps(cuts,ensure_ascii=False),'utf8')
s=(prior/'install.jsx').read_text('utf-8-sig').replace(prior.name,w.name)
s=s.replace('第六节_门内折返并从A门弹出_恒速折返.mp4','第六节_棋盘球和门面反射像.mp4').replace('a===84348&&b===84593','a===85175&&b===85479').replace('a<85479&&b>84593','a<85930&&b>85479')
s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',s)
(w/'install.jsx').write_text(s,'utf-8-sig')
live=(prior/'live.jsx').read_text('utf-8-sig').replace(prior.name,w.name).replace('85700','86200')
(w/'live.jsx').write_text(live,'utf-8-sig')
print('duration',dt,'min clearance',min(p['gap'] for p in frames),'timing',[(k,round(frames[k]['T']-end,3)) for k in (80,130,151,172,210,317,385,415,450)])
