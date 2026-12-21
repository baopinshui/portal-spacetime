from path import *
from boundary import bounds
import cv2 as cv
assert (prev/'full/394.png').read_bytes()==Path('room/000.png').read_bytes()
assert abs(arc(76)-360)<1e-8 and abs(arc(124)-720)<1e-8
angles=np.array([arc(k) for k in np.arange(0,124.01,.1)])
assert np.all(np.diff(angles,2)>0) and np.all(np.diff(angles)>0)
assert bounds(120.13).min()<0 and min(bounds(t).min() for t in np.arange(120.87,124,.01))>0
print('arcs',arc(18),arc(76),arc(124), 'rates',np.diff(angles)[[179,759,-1]]*10)
ext=json.loads(Path('external.json').read_text('utf8'))
for k in [130,724]:
 c=path(k)[1]
 cfg=ext['cfg'].copy()
 cfg['camera']=c['camera']
 cfg['settings']=dict(cfg['settings'],fov=c['fov'])
 Path('v33-'+str(k)+'.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),'utf8')
assert all(r['eye'][2]==height for row in json.loads(Path('samples.json').read_text()) for r in row)
assert all(i is None or i['camera']['state']['q'][1]==aimY for i in ext['views'])
last=json.loads(Path('../chapter-eight-exit/v33-724.json').read_text())
for key in ['forward','up']:
    assert max(abs(np.subtract(cfg['camera'][key],last['camera'][key])))<1e-13
    last['camera'][key]=cfg['camera'][key]
assert cfg==last
v=60*np.array([distance(k)-distance(k+1) for k in range(124,131)])
print('approach speeds',np.round(v,3))
assert np.all(np.diff(v)<0)
q=[np.array(path(k)[1]['camera']['state']['q']) for k in np.arange(108,124.01,.01)]
u=np.linalg.norm(np.diff(q,axis=0),axis=1)*6000
assert np.all(np.diff(u)>0.) and u[-1]>v[0]
print('speed before braking',u[0],u[-1])
assert v[-1]==0 and np.linalg.norm(np.array(path(130)[1]['camera']['state']['q'])-np.array(path(129.999)[1]['camera']['state']['q']))<1e-9
assert all(np.allclose(path(t)[1]['camera']['forward'],path(130)[1]['camera']['forward']) and path(t)[1]['camera']['state']==path(130)[1]['camera']['state'] for t in range(130,725))
a=cv.imread('beyond/130.png')
b=cv.imread('../chapter-eight-exit/beyond/264.png')
print('final view delta',cv.absdiff(a,b).mean())
assert cv.absdiff(a,b).mean()<.05
