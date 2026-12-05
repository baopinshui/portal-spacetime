from pathlib import Path
import cv2 as cv,numpy as np
d=Path('tmp/desk-side')
s=Path('tmp/desk-grid/track.py').read_text(encoding='utf-8-sig').split('def sample')[0];exec(s[:s.index('t=np.linspace')]);d=Path('tmp/desk-side')
def tracks(n,side):
 f=4339+n;i=1;az=np.deg2rad(-4+2.15*716/60+.64*n/60+1.51*1.8*(1-np.exp(-n/108)))
 v=np.array([np.cos(np.deg2rad(36))*np.sin(az),-np.cos(np.deg2rad(36))*np.cos(az),np.sin(np.deg2rad(36))]);eye=np.array([0,1.1,1.27])+15.45*v;fw=-v;r=np.cross(fw,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,fw)
 mid=np.array([0,1.1,1.98]);h=np.array([2.73,1.72,2.18]);ind=smooth(7020,7210,f)
 c=mid+rot(h-mid,.42)+np.array([.94,.342,0])*(.55-.4*ind)+np.array([0,.9,.42])*ind
 a=np.deg2rad(-27)+.42-1.10*ind;A=np.array([np.cos(a),np.sin(a),0]);N=np.array([-np.sin(a),np.cos(a),0]);Z=np.array([0,0,1])
 def proj(p):
  w=p-eye; k=(540/np.tan(np.deg2rad(18.5)))/(w@fw)
  return np.stack([960+k*(w@r),540-k*(w@u)],axis=-1)
 samples=[];normal=[]
 for axis,other in [(A,Z),(Z,A)]:
  for t in [-1,-.5,0,.5,1]:
   p=c+(side*N+t*other)*1.55*1.12
   line=[proj(p+x*axis*1.55*1.12) for x in np.linspace(-.94,.94,80)]
   delta=line[-1]-line[0];perp=np.array([-delta[1],delta[0]])/np.linalg.norm(delta)
   samples.extend(line);normal.extend([perp]*len(line))
 return np.float32(samples),np.float32(normal)
def read(file):
 cap=cv.VideoCapture(str(file));assert cap.isOpened();cap.set(cv.CAP_PROP_POS_FRAMES,2803)
 rows=[]
 for n in range(2803,2824):
  ok,v=cap.read();assert ok;g=cv.cvtColor(v,cv.COLOR_BGR2GRAY);vals=[]
  for side in [-1,1]:
   xy,off=tracks(n,side)
   def at(d):
    ps=xy+d*off;return cv.remap(g,ps[:,0,None],ps[:,1,None],cv.INTER_LINEAR).astype('f').ravel()
   vals.append(np.median(at(0)-.5*(at(-3.5)+at(3.5))))
  rows.append(vals)
 cap.release();return np.array(rows)
old=read('tmp/desk-grid/master.mp4');new=read(d/'master.mp4')
print('face contrasts, last frame before / first after')
for v in [old,new]:print(v[9:11], 'jump',abs(v[10]-v[9]))
assert np.max(abs(new[10]-new[9]))<.15*np.max(abs(old[10]-old[9]))
caps=[cv.VideoCapture(str(f)) for f in ['tmp/desk-grid/master.mp4',d/'master.mp4']]
assert all([round(c.get(i)) for i in [3,4,5,7]]==[1920,1080,60,2901] for c in caps)
for n in [0,2749]:
 for c in caps:c.set(cv.CAP_PROP_POS_FRAMES,n)
 assert np.array_equal(caps[0].read()[1],caps[1].read()[1])
