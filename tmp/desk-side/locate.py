from pathlib import Path
import numpy as np,cv2 as cv
from os import getenv
d=Path('tmp/desk-side')
s=Path('tmp/desk-grid/track.py').read_text(encoding='utf-8-sig').split('def measure(')[0]
exec(s.replace(' return cv.remap(p,x,y,cv.INTER_LINEAR)[mask].astype(float)',' return np.dot(eye-c,[-np.sin(angle),np.cos(angle),0])/np.linalg.norm(eye-c)'))
v=[sample(None,n,1) for n in range(2680,2901)]
hits=[n for n in range(2681,2901) if np.sign(v[n-2680])!=np.sign(v[n-2681])]
print('side switch local, timeline frame, timecode',[(n,4339+n,divmod(4339+n,60)) for n in hits],flush=True)
c=cv.VideoCapture('tmp/desk-grid/master.mp4')
sift=cv.SIFT_create(nfeatures=900);matcher=cv.BFMatcher()
targets=[]
for id in ['a38fc771-6b1c-4f2b-baa5-036a746b86ff','b52612aa-c59f-4174-a2e5-b7f024b3efef']:
 img=cv.imdecode(np.fromfile(str(Path(getenv('LOCALAPPDATA'))/'Temp'/('codex-clipboard-'+id+'.png')),np.uint8),0);targets.append(sift.detectAndCompute(img,None))
rank=[[],[]];start=max(2680,hits[0]-45);c.set(cv.CAP_PROP_POS_FRAMES,start)
for n in range(start,min(hits[0]+46,2901)):
 ok,p=c.read();assert ok;kp,ds=sift.detectAndCompute(cv.resize(cv.cvtColor(p,cv.COLOR_BGR2GRAY),(640,360)),None)
 for j,(k,dsc) in enumerate(targets):
  a=[x for x,y in matcher.knnMatch(dsc,ds,k=2) if x.distance<.79*y.distance]
  if len(a)<4:continue
  T,M=cv.estimateAffinePartial2D(np.float32([k[t.queryIdx].pt for t in a]),np.float32([kp[t.trainIdx].pt for t in a]),ransacReprojThreshold=1.25)
  rank[j].append((int(M.sum()),n))
print('reference matches', [sorted(r,reverse=True)[:3] for r in rank])
