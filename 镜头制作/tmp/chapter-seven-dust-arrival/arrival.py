from pathlib import Path
import numpy as np, json, os, sys, copy, shutil
from scipy.spatial.transform import Rotation,Slerp
w=Path(__file__).resolve().parent;old=w.parent/'chapter-seven-simple-orbit'
states=json.loads((old/'states.json').read_text('utf8'));base=states[0]
def smooth(t):
 x=np.clip(t,0.,1.);return x**3*(10+x*(-15+6*x))
def travel(k,last,wing=35):
 if k>last-wing:return 1-travel(last-k,last,wing)
 return (wing*((k/wing)**3-.5*(k/wing)**4) if k<wing else k-wing/2)/(last-wing)
def angle(v):return np.arctan2(v[2],v[0])
def horizontal(th):return np.array([np.cos(th),0,np.sin(th)])
def unit(v):return v/np.linalg.norm(v)
def yaw(b):return np.arctan2(b[0][2],b[0][0])
def basis(t):return np.array([[np.cos(t),0,np.sin(t)],[0,1,0],[-np.sin(t),0,np.cos(t)]])
def mix(a,b,t):return (1-t)*a+t*b
def geom():
 sys.path.insert(0,str(Path(os.environ['TEMP'])/'np-grmhd-h5py'))
 import h5py
 meta=json.loads((w.parents[1]/'examples/extended-results/dust_rel_flip.metadata.json').read_text('utf8'));g=meta['geometry']
 with h5py.File('E:/传送门计算结果/rebuild-11/highres/production/dust_rel_flip/simulation.h5') as h:
  t=h['trajectory/tau'][0];q=h['trajectory/state'][0]
 gamma=1/np.sqrt(1-(g['speed']/meta['c'])**2);phase=gamma*t*g['omega'];cs=np.cos(phase);sn=np.sin(phase)
 u=g['radius']+q[:,0];z=q[:,1]+meta['a']-np.pi*meta['h']/2
 cube=np.array([(u*cs-gamma*z*sn).mean(),0.,(-u*sn-gamma*z*cs).mean()])
 A=g['radius']*np.array([cs,0,-sn]);Arot=basis(np.pi-phase)
 return cube,A,Arot
cube,endA,endBasis=geom()
A=np.array(base['mouths'][1]['center']);B=np.array(base['mouths'][0]['center']);endB=np.array(states[-1]['mouths'][0]['center'])
arot=yaw(base['mouths'][1]['basis']);brot=yaw(base['mouths'][0]['basis'])
ea=np.array(base['eye'])-A;th0=angle(ea);r0=np.hypot(ea[0],ea[2]);f0=np.array(base['forward']);aim0=ea+f0*np.linalg.norm(ea)
# Set up the next shot from the cube's side, with an unobstructed view of its starting volume.
endEye=cube+3.60*horizontal(np.deg2rad(-53))+np.array([0,1.4,0]);endOff=endEye-endA;thEnd=angle(endOff)
thetaA=yaw(endBasis);thetaA=arot+np.arctan2(np.sin(thetaA-arot),np.cos(thetaA-arot))
# Conservative 2-D image overlap of the unfolded copy and the actual A aperture.
def nested(s):
 from scipy.spatial import ConvexHull
 import cv2
 B,A=s['mouths'];a,b=[np.array(m['center']) for m in (A,B)];ma,mb=[np.array(m['basis']) for m in (A,B)]
 e=np.array(s['eye']);f=unit(np.array(s['forward']));right=unit(np.cross(f,[0,1,0]));up=unit(np.cross(right,f));axes=np.array([right,up,f])
 R=mb.T@np.diag([-1.,1,-1])@ma;ae=a+R.T@(a-b);ang=np.arange(80)*2*np.pi/80
 circ=np.array([np.cos(ang),np.sin(ang),0*ang]).T
 def points(radius,thick):
  return np.concatenate([(radius*circ+[0,0,side*thick])@ma+a for side in (-1,1)])
 def hull(x):
  c=(x-e)@axes.T
  if c[:,2].max()<.02:return None
  if c[:,2].min()<.02:return 'behind'
  return cv2.convexHull(np.asarray(c[:,:2]/c[:,2,None],np.float32))
 tube=s['params']['a'];p=hull(points(2.30,tube))
 def area(x):
  q=hull((x-b)@R+a)
  if q is None:return 0.
  if isinstance(q,str):return 99.
  return cv2.intersectConvexConvex(p,q)[0]*1e6
 # The reflected chart is unfolded onto the camera side; if the original target is on the wrong side of B it cannot be reached.
 sign=np.sign(np.dot(e-a,ma[2]));dep=np.dot(a-b,mb[2])*sign
 extent=2.4*np.sqrt(1-(mb[2]@ma[2])**2)+tube
 if dep+extent<=0:return 0.
 marker=a+(2+tube+.7)*ma[1]
 plaque=marker+np.array([[i*.38,j*.5,k*.1] for i in (-1,1) for j in (-1,1) for k in (-1,1)])@ma
 return max(area(points(2.3,tube)),area(plaque))
LIFT=4.0
def design(bstart,bend,spin,astart,aend,bspin0,bspin1,eyeturn=1):
 frames=copy.deepcopy(states)
 for i,s in enumerate(frames):
  ua=smooth((i-astart)/(aend-astart));aa=mix(A,endA,ua);ma=basis(mix(arot,thetaA,ua));ub=smooth((i-bstart)/(bend-bstart))
  # Arc outside A's aperture; endpoints are exact absolute world positions.
  anchor=mix(A,endA,ub);v0=B-A;v1=endB-endA;r=mix(np.hypot(*v0[[0,2]]),np.hypot(*v1[[0,2]]),ub)
  phi0=angle(v0);phi1=angle(v1)+spin*2*np.pi;bb=anchor+r*horizontal(mix(phi0,phi1,ub));bb[1]+=mix(v0[1],v1[1],ub)
  mb=basis(mix(brot,0,smooth((i-bspin0)/(bspin1-bspin0))))
  for m,center,orient in zip(s['mouths'],[bb,aa],[mb,ma]):m.update(center=center.tolist(),basis=orient.tolist())
  pull=smooth(i/55);approach=smooth((i-235)/119);r=mix(mix(r0,7.4,pull),np.hypot(*endOff[[0,2]]),approach)
  # Begin in the original camera/door relative azimuth; bring the last arc around to the block side.
  orbitPhase=travel(i,355);delta=0
  th=th0+eyeturn*2*np.pi*orbitPhase+delta*smooth((i-70)/270)
  off=mix(mix(r0,7.4,pull),3.60,smooth((i-282)/73))*horizontal(th+(-53*np.pi/180-th0)*approach);off[1]=mix(ea[1],1.4,pull)+LIFT*smooth((i-50)/62)*(1-smooth((i-185)/80));eye=mix(aa,cube,approach)+off
  targ=aa+mix(aim0,np.array([0,.78,0]),pull);targ=mix(targ,.21*cube+.79*aa+np.array([0,.72,0]),approach)
  targ-=.25*smooth((i-300)/55)*unit(np.cross(targ-eye,[0,1,0]))
  s['settings']['fov']=mix(s['settings']['fov'],88.,smooth((i-227)/92));s['eye']=eye.tolist();s['forward']=unit(targ-eye).tolist()
 return frames
if __name__=='__main__':
 import sys
 args=tuple(map(int,sys.argv[1:])) if len(sys.argv)>1 else (75,115,0,70,210,75,115,-1)
 frames=design(*args);areas=np.array([nested(s) for s in frames]);print('center',cube,'A',endA,'eye',endEye,'max overlap',areas.max(),'bad frames',np.flatnonzero(areas>2)[::4],flush=True)
 (w/'states.json').write_text(json.dumps(frames,separators=(',',':'),ensure_ascii=False),'utf8')
 shutil.copyfile(old/'shot.html',w/'shot.html');(w/'render.cjs').write_text((old/'render.cjs').read_text().replace('18726','18728'),'utf8')




