from path import *
from boundary import bounds
import cv2 as cv
assert cv.absdiff(cv.imread(str(prev/'full/394.png')),cv.imread('room/000.png')).mean()<.1
assert abs(travel(cut)-trip)<1.e-8
angles=np.array([arc(k) for k in range(41,124)])
assert np.max(abs(np.diff(angles,2)-alpha))<2e-12
target=degrees(yaw0)-degrees(phi0)+90.
assert abs(headAngle(begin)-target)<1.e-9
assert all(path(t)[0]['eye']==path(0)[0]['eye'] for t in range(42))
assert all(headAngle(t)-target-arc(t)>0 for t in range(42,118))
assert bounds(121.1).min()<0 and min(bounds(t).min() for t in np.linspace(121.85,123,116,endpoint=False))>0
print('constant angular acceleration (deg/s^2)',alpha*3600,'start heading change',headAngle(begin),'lead',lead)
ext=json.loads(Path('external.json').read_text('utf8'))
for k in [130,724]:
 c=path(k)[1]
 cfg=ext['cfg'].copy()
 cfg['camera']=c['camera']
 cfg['settings']=dict(cfg['settings'],fov=c['fov'])
 Path('v33-'+str(k)+'.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),'utf8')
assert all(r['eye'][2]==height for row in json.loads(Path('samples.json').read_text()) for r in row)
assert all(i is None or i['camera']['state']['q'][1]==aimY for i in ext['views'])
assert all(abs(radius(t)-4.65)<1e-12 for t in range(79,124))
assert min(np.diff([radius(t) for t in range(124)]))>=0
edge=5.86+(2.05-16.2/2)*.17
assert zoom==3.6 and abs(edge-R-.1815)<1.e-8
print("radius before",r0,"now",R,"desk edge",edge,"clearance",edge-R)
def pt(t):return np.array(path(t)[1]['camera']['state']['q'])
q=np.array([pt(t) for t in range(123,132)])
assert np.max(abs((q[:,[0,2]]-aim)@right))<1e-12
v=np.diff(q[:,[0,2]]@F)*60*zoom
print('speed in room m/s',v)
eps=1.e-5
incoming=60*(pt(cut)-pt(cut-eps))/eps
outgoing=60*(pt(cut+eps)-pt(cut))/eps
print('tangent before, after',incoming,outgoing)
assert np.linalg.norm(incoming-outgoing)<.001
assert np.allclose(np.diff(v[:5]),acc*60)
assert v[4]>v[5]>v[6]>v[7]==0
assert abs(advance(130)-advance(129.999))<1e-9
assert all(np.allclose(path(t)[1]['camera']['forward'],path(130)[1]['camera']['forward']) and path(t)[1]['camera']['state']==path(130)[1]['camera']['state'] for t in range(130,725))
assert np.isclose(np.linalg.norm(incoming)*zoom,60*v0)
assert np.allclose(q[-1,:3],[aimX,aimY,aimZ])
print("stop at",q[-1],"zoom",zoom,"hand",hand)

assert all(i is None or abs(i['camera']['forward'][1])<1e-13 for i in ext['views'])
assert all(path(t)[1]['camera']['forward'][1]==0. for t in range(112,725))
assert all(i['camera']['up']==[0,1,0] for i in ext['views'] if i)

assert ext['cfg']['mouths']==prior['cfg']['mouths']
assert ext['cfg']['objects']==prior['cfg']['objects']
assert abs(zoom*((center-pt(cut)[[0,2]])@F)-depth)<1.e-10
assert np.allclose(pt(stop),prior['views'][130]['camera']['state']['q'])
assert np.allclose(path(130)[1]['camera']['forward'],prior['views'][130]['camera']['forward'])
assert np.isclose(aimFov,prior['views'][130]['fov'])
def key(s):
    return begin+sqrt(2*s/(R*radians(alpha)))
start,end=key(s0),key(s1)
assert np.all(np.diff([hypot(*xy(t)) for t in np.linspace(start,cut,501)]) <= 1.e-10)
assert np.allclose([xy(t)[0] for t in np.linspace(end,stop,100)],exitX)
assert np.allclose([headAngle(t) for t in np.linspace(end,stop,100)],720+turn)
assert abs(headAngle(100)-turn-arc(100)-57.)<1e-9
for t in [start,end,cut,brake,stop]:
    u=1e-5
    assert np.linalg.norm(np.subtract(xy(t+u),xy(t))+np.subtract(xy(t-u),xy(t)))<2e-10
# True angle of the position vector counts two complete revolutions.
tt=np.linspace(begin,cut,8201)
p=np.array([xy(t) for t in tt])
theta=np.unwrap(np.arctan2(p[:,1],p[:,0]))
assert abs(theta[-1]-theta[0]-4*pi)<1e-10
assert np.min(np.diff(theta))>0
speed=np.linalg.norm(p[1:]-p[:-1],axis=1)*6000
assert np.min(np.diff(speed))>0
print('bend',start,end,'exit X',exitX,'straight before opening',-endY,'depth',depth)
print('angular travel',degrees(theta[-1]-theta[0]),'exit view vs velocity',headAngle(cut)-turn-720)

