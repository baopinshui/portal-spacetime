from path import *
from boundary import bounds
old=json.loads((original/'samples.json').read_text())
new=json.loads(Path('samples.json').read_text())
assert mark+start==134418
for k in range(opening):
    assert np.allclose([[*i['eye'],*i['basis'],i['hfov'],i['time']] for i in old[k]], [[*i['eye'],*i['basis'],i['hfov'],i['time']] for i in new[k]],atol=1e-11,rtol=0)
r=path(mark)[0]
orig=old[101][27]
assert np.allclose(r['eye'],orig['eye']) and r['hfov']==orig['hfov']
def px(z):
    p=np.array([9*cos(exitPhi),9*sin(exitPhi),z])
    dx,dy,dz=np.array(r['basis']).reshape(3,3)@(p-r['eye'])
    f=360/tan(radians(r['hfov']/2))
    return np.array([494+dx*f/dz,258.5-dy*f/dz])
print('outer wall edge in supplied screenshot coordinates',px(8),px(0))
assert np.linalg.norm(px(8)-[393,110])<5 and np.linalg.norm(px(0)-[394,342])<9
eps=1e-5
def vel(t):return (np.array(xy(t+eps))-xy(t-eps))/(2*eps)
assert np.max(abs(np.array([np.linalg.norm(vel(t)) for t in np.linspace(mark,brake,600)])-v0))<1.e-6
assert np.all(np.diff([np.linalg.norm(vel(t)) for t in np.linspace(brake,stop,150)])<0.)
assert np.isclose(v0,61.85865460191358/60)
assert np.isclose(zoom,3.6) and np.isclose(depth,35.11314293197)
assert np.isclose(xy(cut)[1],0)
assert np.allclose([xy(t)[0] for t in np.linspace(cut+endY/v0,stop,100)],exitX)
assert np.allclose([headAngle(t) for t in np.linspace(cut+endY/v0,stop,100)],turn+endAngle)
assert bounds(hand-1+.15).min()<0 and min(bounds(t).min() for t in np.linspace(hand-.15,cut,100,endpoint=False))>0
assert np.allclose([path(k)[1]['camera']['forward'][1] for k in range(hand,725)],0)
assert np.allclose([path(k)[1]['camera']['state']['q'] for k in range(hold,725)],prior['views'][130]['camera']['state']['q'])
assert np.allclose([path(k)[1]['camera']['forward'] for k in range(hold,725)],prior['views'][130]['camera']['forward'])
print('speed',v0*60,'frame times',mark,cut,brake,stop,'hold',hold)
ext=json.loads(Path('external.json').read_text('utf8'))
for k in [hold,724]:
 c=path(k)[1]
 cfg=ext['cfg'].copy()
 cfg['camera']=c['camera']
 cfg['settings']=dict(cfg['settings'],fov=c['fov'])
 Path('v33-'+str(k)+'.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),'utf8')
