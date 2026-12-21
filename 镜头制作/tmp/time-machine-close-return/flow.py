import cv2, numpy as np,sys
from pathlib import Path
d=Path('tmp/time-machine-close-return');src=Path('tmp/time-machine-direct-return')
def frame(k):
 if k<0:return Path('tmp/time-machine-pass/delivery')/('f%04d.jpg'%(1982+k))
 return (Path(sys.argv[1]) if len(sys.argv)>1 else src/'delivery')/('f%04d.jpg'%k)
def read(k):
 x=cv2.resize(cv2.imread(str(frame(k)),0),(640,360),interpolation=cv2.INTER_AREA);return x
def rot(a,b):
 mask=np.full(a.shape,255,np.uint8);mask[:85,:113]=0
 x=cv2.goodFeaturesToTrack(a,500,.004,7,mask=mask);y,st,err=cv2.calcOpticalFlowPyrLK(a,b,x,None,winSize=(19,19))
 sel=(st.ravel()>0)&(err.ravel()<22)
 m,_=cv2.estimateAffinePartial2D(x[sel],y[sel],method=cv2.RANSAC,ransacReprojThreshold=1.25)
 return np.rad2deg(np.arctan2(m[1,0],m[0,0])) if m is not None else 0.
ks=list(range(-32,386,2));prev=read(ks[0]);v=[]
for k in ks[1:]:
 cur=read(k);v.append(rot(prev,cur));prev=cur
for lo,hi in [(-32,-16),(-16,0),(0,12),(12,26),(26,40),(40,60),(60,80),(80,100),(100,120),(120,150),(150,200),(200,280),(280,384)]:
 a=[r for k,r in zip(ks[1:],v) if lo<k<=hi];print(lo,hi,'deg/frame',round(np.mean(a)/2,3),'turn',round(sum(a),2))
np.savez(d/('flow-'+('new' if len(sys.argv)>1 else 'old')+'.npz'),k=ks[1:],v=v)

