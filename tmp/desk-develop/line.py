import numpy as np,cv2
from pathlib import Path
d=Path('tmp/desk-develop')
def measure(p):
 im=cv2.imdecode(np.fromfile(p,dtype=np.uint8),1)
 b,g,r=cv2.split(im.astype('int16'))
 region=np.zeros_like(b,dtype=bool);region[300:880,540:1380]=True
 m=((r>115)&(r>g+75)&(r>b+70)&region).astype('uint8')
 n,l,st,_=cv2.connectedComponentsWithStats(m);j=1+np.argmax(st[1:,4]); y,x=np.where(l==j)
 pts=np.c_[x,y]; mean=pts.mean(axis=0);_,_,v=np.linalg.svd(pts-mean,full_matrices=False);a=(pts-mean)@v.T
 edge=np.linspace(a[:,0].min()+8,a[:,0].max()-8,34); loc=[np.mean(a[:,1][(a[:,0]>=a0)&(a[:,0]<a1)]) for a0,a1 in zip(edge,edge[1:])]
 print(p.name,'red pixels',len(pts),'approx length',round(np.ptp(a[:,0])),'peak centerline deviation',round(max(abs(np.array(loc))),2))
for f in ['sample1575.jpg','sample1675.jpg','sample1944.jpg','pr10018.png']:
 if (d/f).exists():measure(d/f)
