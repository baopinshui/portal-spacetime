from project import *
import cv2
def outline(p,frame):
 hull=np.array([project(p,front+[x*.54*.91,y*.54*.42,0]) for x,y in [(-1,-1),(-1,1),(1,1),(1,-1)]])
 c=hull.mean(0);lines=[]
 for a,b in zip(hull,np.roll(hull,-1,axis=0)):
  u=(b-a)/np.linalg.norm(b-a);normal=np.array([-u[1],u[0]])
  if (a-c)@normal<0:normal=-normal
  base=a+(b-a)*np.linspace(.12,.88,54)[:,None];steps=np.arange(-13.,13.,.25)
  coords=base[:,None,:]+normal*steps[None,:,None]
  vals=cv2.remap(frame,coords[:,:,0].astype('float32'),coords[:,:,1].astype('float32'),cv2.INTER_LINEAR)
  g=vals[:,6:]-vals[:,:-6];ind=g.argmax(1);edge=steps[ind+3]
  offsets=base+edge[:,None]*normal
  vx,vy,x,y=cv2.fitLine(offsets.astype('float32'),cv2.DIST_HUBER,0,.001,.001).ravel()
  n=np.array([vy,-vx]);lines.append([*n,n@[x,y]])
 return np.array([np.linalg.solve(np.array([a[:2],b[:2]]),[a[2],b[2]]) for a,b in zip(lines,np.roll(lines,1,axis=0))])
def measured(p,f):
 im=cv2.imdecode(np.fromfile(f,np.uint8),cv2.IMREAD_GRAYSCALE).astype('float32');return outline(p,im)
def series(folder,new=None):
 pts=[]
 for k in range(2193,2236):
  cam=poses[k] if new is None else new[k-2140]
  if folder==d/'delivery':f=folder/f'f{k:04}.jpg'
  else:
   j=int(k>=2207);f=folder/f'part{j}'/f'f{k-2207*j:04}.jpg'
  pts.append(measured(cam,f).mean(0))
 return np.array(pts)
def report(a):
 print('overshoot, backwards',np.round(np.max((a-a[-1])*[1,-1],axis=0),2),np.round([max(np.maximum.accumulate(a[:,0])-a[:,0]),max(a[:,1]-np.minimum.accumulate(a[:,1]))],2))
if __name__=='__main__':
 p=json.loads((d/'poses.json').read_text());a=series(old);b=series(d/'delivery',p);report(a);report(b);print(b[::3].round(1))
