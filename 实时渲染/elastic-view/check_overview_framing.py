"""Check the moving mouth's retarded silhouette throughout the shot."""
import json, pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
frames = json.loads((ROOT/'elastic-view/video-rel-overview/frames.json').read_text(encoding='utf8'))
u = frames[0]['uniforms']
def arg(key): return np.array(u[key]['args'][0])
eye=arg('uCamQ'); right=arg('uCamRight')[1:]; up=arg('uCamUp')[1:]; forward=arg('uCamForward')[1:]
tan=float(u['uTanHalfFov']['args'][0]); gamma=1/(1-.4**2)**.5
# An enclosing cylinder of the entire finite-thickness mouth; sample its two
# end rings with much finer angular spacing than one display pixel.
angle=np.linspace(0,2*np.pi,1440,endpoint=False)
x=np.tile(2.3*np.cos(angle),2); y=np.tile(2.3*np.sin(angle),2)
z=np.repeat([-.3,.3],len(angle))
times=np.array([f['uniforms']['uEpochSeconds']['args'][0] for f in frames])[:,None]
lo=np.broadcast_to((times-40)/gamma,(600,len(z))).copy(); hi=np.broadcast_to(times/gamma+1,lo.shape).copy()
def event(tau):
    a=gamma*.4/3*tau; c=np.cos(a); s=np.sin(a)
    p=np.stack([-1-3*c+x*c+gamma*z*s,np.broadcast_to(y,c.shape),3*s-x*s+gamma*z*c],axis=-1)
    return gamma*tau+gamma*.4*z,p
for _ in range(32):
    tau=(lo+hi)/2; t,p=event(tau)
    early=t+np.linalg.norm(p-eye,axis=-1)<times
    lo=np.where(early,tau,lo); hi=np.where(early,hi,tau)
_,moving=event((lo+hi)/2)
static=np.stack([-10+x,y,z],axis=-1)
report={}
for name,p in [('static',static),('moving',moving)]:
    d=p-eye; depth=d@forward
    screen=np.stack([d@right/(depth*tan),d@up/(depth*tan)*1920/1080],axis=-1)
    bounds=[screen.reshape(-1,2).min(axis=0).tolist(),screen.reshape(-1,2).max(axis=0).tolist()]
    assert np.min(depth)>0 and np.max(np.abs(screen))<.96,(name,bounds)
    report[name]={'normalizedFrameBounds':bounds,'minBorderPixels':float(np.min((1-np.abs(screen))*[960,540]))}
report['note']='600 camera events; light-travel delay solved for a conservative enclosing cylinder, 2880 surface samples per event.'
(ROOT/'视频输出/双门同框/构图检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
