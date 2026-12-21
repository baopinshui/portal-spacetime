from path import *
from boundary import bounds
old=json.loads((original/'samples.json').read_text())
new=json.loads(Path('samples.json').read_text())
assert mark+start==134418
for k in range(int(panStart)):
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
assert np.allclose([headAngle(t) for t in np.linspace(panEnd,stop,100)],turn+endAngle)
assert bounds(hand-1+.15).min()<0 and min(bounds(t).min() for t in np.linspace(hand-.15,cut,100,endpoint=False))>0
assert np.allclose([path(k)[1]['camera']['forward'][1] for k in range(107,725)],0)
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

# Compare the new turn against the last approved camera path and lens.
previous=json.loads(Path('../chapter-eight-green-exit/external.json').read_text())
for k in range(opening,hold+1):
    old=previous['views'][k]
    new=path(k)[1]
    assert old['camera']['state']==new['camera']['state']
    if k==mark or k>=panEnd:
        assert np.allclose(old['camera']['forward'],new['camera']['forward'],atol=1e-11)
        assert np.isclose(old['fov'],new['fov'])
def from_view(c):
    x,y,z=c['camera']['forward']
    return degrees(atan2(x,-z))
yaw=np.array([from_view(path(k)[1]) for k in range(95,119)])
prevYaw=np.array([from_view(previous['views'][k]) for k in range(95,119)])
print('degrees / frame, from 00:37:20:18')
for label,y in [('old',prevYaw),('new',yaw)]:
    w=np.diff(y)
    print(label,np.round(w[6:21],3),'peak delta',abs(np.diff(w)).max())
assert np.min(np.diff(yaw))>=0 and np.max(abs(np.diff(yaw,2)))<1.2
assert np.all(np.diff(yaw[2:22],2)<0)
assert from_view(path(cut)[1]) < aimYaw-3
for t in [panStart,mark,panEnd]:
    h=0.001
    f=headAngle
    left=(f(t)-2*f(t-h)+f(t-2*h))/h**2
    rightAcc=(f(t+2*h)-2*f(t+h)+f(t))/h**2
    assert abs(left-rightAcc)<.005,(t,left,rightAcc)
# Verify actual screen-space motion at 720px review size, including the lens easing.
def doorA(k):
    u=path(k)[1]
    q=u['camera']['state']['q']
    f=360/tan(.5*radians(u['fov']))
    x,y,z=np.subtract(ext['cfg']['mouths'][0]['center'],q)
    theta=radians(from_view(u))
    return 360+f*(x*cos(theta)+z*sin(theta))/(np.array([x,y,z])@u['camera']['forward'])
pxpos=np.array([doorA(k) for k in range(101,121)])
print('A position',pxpos.round(1))
assert np.all(np.diff(pxpos)<0.)
