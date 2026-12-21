from path import *
from boundary import bounds
import cv2 as cv
m=path(0)[0]
assert (prev/'full/394.png').read_bytes()==Path('room/000.png').read_bytes()
angles=np.array([path(k)[2] for k in range(225)])
assert np.all(np.diff(angles[7:])>0.) and abs(path(125.5)[2]-360)<1e-8 and abs(angles[-1]-720)<1e-8
assert bounds(214.2).min()<0. and min(min(bounds(t)) for t in np.arange(214.8,224,.1))>0.
e=json.loads(Path('external.json').read_text())
assert len(e['cfg']['mouths'])==2 and [i['weylScale'] for i in e['cfg']['mouths']]==[1,.5]
assert [o['type'] for o in e['cfg']['objects']]==['plane']
p=np.array([i['camera']['state']['q'] for i in e['views'][215:265]])
v=np.linalg.norm(np.diff(p,axis=0),axis=1)*60
print('speed (m/s)',v[::6].round(3),v[-1])
def position(t):return np.array(path(t)[1]['camera']['state']['q'])
# Last 1/60 s mean speed includes the last sliver of travel. Check the terminal derivative instead.
terminal=60*np.linalg.norm(position(264.)-position(263.999))/.001
print('end derivative',terminal)
assert terminal<1.e-5 and np.linalg.norm(p[-1]-p[-2])<.001 and v[-14]>15 and all(np.diff(v[-14:])<0)
assert e['views'][264]['camera']['state']['q']==[-1.45,3.55,8.95]
assert abs(e['views'][264]['fov']-69)<1e-8
v0=np.array(e['views'][264]['camera']['forward'])*[1,0,1]
back=np.array(e['views'][265]['camera']['forward'])*[1,0,1]
assert np.linalg.norm(np.cross(v0,back))<1e-8 and v0@back<0
for k in [264,724]:
 cfg=e['cfg'].copy()
 cfg['camera']=path(k)[1]['camera']
 cfg['settings']=dict(cfg['settings'],fov=69.)
 Path('v33-'+str(k)+'.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),'utf8')
print('to next',np.array(path(724)[1]['camera']['forward']).round(6))
