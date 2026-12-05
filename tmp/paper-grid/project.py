from pathlib import Path
import numpy as np,cv2,json
d=Path('tmp/paper-grid')
cam=json.loads((d/'paper-camera.json').read_text());v=cv2.VideoCapture('剪辑/视频/paper-portal.mp4')
# Estimate geometric registration of the top and bottom collar in the baked shot.
def project(n,points):
 c=cam[n][0];eye=np.array(c['eye']);f=np.array(c['target'])-eye;f/=np.linalg.norm(f);r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);up=np.cross(r,f);w=points-eye;dep=w@f
 return np.c_[960+540*(w@r)/np.tan(np.deg2rad(c['fov']/2))/dep,540-540*(w@up)/np.tan(np.deg2rad(c['fov']/2))/dep]
def ring(z):
 t=np.linspace(0,np.pi,401);seg=np.linspace(-1.55,1.55,500)
 xy=np.vstack([np.c_[seg,np.ones_like(seg)*-1],np.c_[1.55+np.sin(t),-np.cos(t)],np.c_[seg[::-1],np.ones_like(seg)],np.c_[-1.55-np.sin(t),np.cos(t)]])
 return np.c_[xy,np.full(len(xy),z)]
if __name__=='__main__':
 for n in [1820,1925,2015]:
  v.set(1,n);ok,im=v.read();assert ok;out=im.copy()
  for z in [.41,-.41]:
   p=project(n,ring(z));cv2.polylines(out,[p.round().astype('int32')],True,(0,40,230),2)
  tile=np.hstack([cv2.resize(im,(520,292)),cv2.resize(out,(520,292))]);cv2.imencode('.jpg',tile)[1].tofile(str(d/f'proj{n}.jpg'))
