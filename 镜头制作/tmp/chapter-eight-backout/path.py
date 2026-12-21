from pathlib import Path
import json,math as m,sys,numpy as np
from math import cos,sin,radians,atan2,degrees,tan
import importlib.util
spec=importlib.util.spec_from_file_location('incoming','../chapter-eight-clock-edges/path.py')
pre=importlib.util.module_from_spec(spec)
spec.loader.exec_module(pre)
old=json.loads(Path('../chapter-eight-clock-edges/take.json').read_text('utf8'))
base=old['base']
last=old['frames'][-1]
cube={**old['cube'],'position':last['location'],'size':[v*.5 for v in old['cube']['size']],'angles':old['arrivalAngles'],'velocity':[0,0,0],'proper':12*pre.C,'time':0}
source=pre.prior
ma,mb=pre.ma,pre.mb
ramp=pre.ramp
mix,ease,ss,rad=pre.mix,pre.ease,pre.ss,radians
N=200
duration=121.
gate0,gate1=85,186
pstart=pre.pos0+pre.lift*pre.ey
pfinish=np.array([.34,1.68,6.90])
centers=[np.array([-2.54,0.,.2]),np.array([2.84,0.,.2])]
zoomstart,zoomend=112,179
def pose(k):
 r=pre.finish-k*(pre.finish-pre.enter)/duration
 state,_=pre.pose(r)
 if k>=78:
  state['q']=(np.array(state['q'])+(pfinish-pstart)*ease(k,78,179)).tolist()
 view=mix(pre.detail,np.array([-30.0,-4.7]),ease(k,0,43))
 view=mix(view,np.array([5.4,-18.1]),ease(k,36,100))
 view=mix(view,np.array([-3.2,-10.5]),ease(k,94,172))
 f=mix(pre.focal(last['fov']),pre.focal(94.),ease(k,0,46))
 f=mix(f,pre.focal(83.5),ease(k,zoomstart,zoomend))
 yaw,pit=view;ang=rad(yaw+31);pit=rad(pit)
 local=np.array([[cos(ang),0,sin(ang)],[-sin(ang)*sin(pit),cos(pit),cos(ang)*sin(pit)],[sin(ang)*cos(pit),sin(pit),-cos(ang)*cos(pit)]])
 if r<pre.ka:rot=local@ma
 elif r<pre.kb:rot=local*[1,1,-1]
 else:rot=(local*[-1,1,-1])@mb
 # Only the camera retraces its path. The clocks advance through the inverse transition.
 ct=last['camera']['coordinateTime']*2+(k+1)/60*pre.C
 if r>=pre.kb:ct*=.5
 cam=dict(state=state,mode='static',E=[[0,*x] for x in rot.tolist()],U=[1,0,0,0],forward=rot[2].tolist(),up=rot[1].tolist(),coordinateTime=ct,properTime=last['camera']['properTime']+(k+1)*pre.C/60)
 return cam,pre.lens(f),pre.unit(r)
def mouths(k):
 t=ease(k,gate0,gate1)
 if t==0:return source['mouths']
 result=[]
 for i,mouth in enumerate(source['mouths']):
  pos=mix(np.array(mouth['center']),centers[i],t)
  a=rad(mix((31,-33)[i],(90,-90)[i],t))
  c,s=(0.,(1.,-1.)[i]) if t==1 else (cos(a),sin(a))
  result.append({**mouth,'center':pos.tolist(),'basis':[[c,0.,-s],[0.,1.,0.],[s,0.,c]]})
 return result
def sample(k):
 cam,f,u=pose(k)
 return dict(k=k,camera=cam,fov=f,scale=u,fade=1-ease(k,22,79),mouths=mouths(k),info=k in (0,35,90,150,199))
def generate():
 frames=[]
 for k in range(N):
  fr=sample(k)
  if 5<=k<185:fr['samples']=[sample(k+dt) for dt in (-.16,0,.16)]
  frames.append(fr)
 assert np.allclose(frames[0]['camera']['E'],last['camera']['E']) and frames[0]['camera']['state']==last['camera']['state']
 obj=dict(base=base,cube=cube,frames=frames)
 Path('take.json').write_text(json.dumps(obj,separators=(',',':')),'utf8')
 end={**source,'mouths':frames[-1]['mouths'],'camera':frames[-1]['camera'],'objects':base,'settings':{**source['settings'],'fov':frames[-1]['fov'],'clockShift':True}}
 Path('next.json').write_text(json.dumps(end,ensure_ascii=False,indent=1),'utf8')
 print('pass',[(f['k'],round(f['scale'],5)) for f in frames if f['camera']['state']['chart']], 'end',end['camera']['state'])
if __name__=='__main__':generate()

