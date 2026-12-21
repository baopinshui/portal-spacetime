import cv2 as cv,numpy as np,os
from pathlib import Path
q=cv.imdecode(np.fromfile(str(Path(os.getenv('LOCALAPPDATA'))/'Temp'/'codex-clipboard-ae85e4a5-1cdf-498e-bf3f-2c9d6d971ed7.png'),np.uint8),cv.IMREAD_GRAYSCALE)
print('Image',q.shape)
c=cv.VideoCapture('tmp/desk-depth/properties.mp4')
s=cv.SIFT_create(nfeatures=850);kp,ds=s.detectAndCompute(q,None)
m=cv.BFMatcher();rank=[]
def sample(n):
 c.set(cv.CAP_PROP_POS_FRAMES,n);ok,p=c.read()
 v=cv.cvtColor(cv.resize(p,(576,324),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY);k,d=s.detectAndCompute(v,None);matches=m.knnMatch(ds,d,k=2);a=[x for x,y in matches if x.distance<.78*y.distance]
 if len(a)<4:return (0,n)
 P,I=cv.estimateAffinePartial2D(np.float32([kp[t.queryIdx].pt for t in a]),np.float32([k[t.trainIdx].pt for t in a]),ransacReprojThreshold=1.7);return (int(I.sum()) if I is not None else 0,n)
for n in range(0,2901,50):rank.append(sample(n))
print('coarse',sorted(rank,reverse=True)[:6],flush=True)
best=max(rank)[1]
print('fine',sorted([sample(n) for n in range(max(0,best-55),min(2901,best+56),4)],reverse=True)[:6])
