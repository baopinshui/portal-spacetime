import cv2, numpy as np, math
from pathlib import Path
cv2.setNumThreads(3)
d=Path('tmp/chapter-five-switch')
def get(c,k):
 c.set(1,k);ok,f=c.read();assert ok
 return cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
def match(a,b):
 # Match different ground footprints in a common scale space. The query is the wider view.
 sift=cv2.SIFT_create(contrastThreshold=.009,edgeThreshold=13)
 kp,db=sift.detectAndCompute(b,None)
 best=None
 for div in [1,1.5,2,3,4.5,6,8,11,14,18,24]:
  if a.shape[0]/div<20:continue
  y=cv2.resize(a,None,fx=1/div,fy=1/div,interpolation=cv2.INTER_AREA)
  for mag in [1,2] if div>=3 else [1]:
   Y=cv2.resize(y,None,fx=mag,fy=mag,interpolation=cv2.INTER_CUBIC) if mag>1 else y
   B=cv2.resize(b,None,fx=mag,fy=mag,interpolation=cv2.INTER_CUBIC) if mag>1 else b
   ky,dy=sift.detectAndCompute(Y,None)
   if mag==1:kb,des=kp,db
   else:kb,des=sift.detectAndCompute(B,None)
   if dy is None or len(ky)<4:continue
   matches=cv2.BFMatcher().knnMatch(dy,des,k=2)
   mm=[m for m,n in matches if m.distance<.83*n.distance]
   if len(mm)<4:continue
   X=np.float32([ky[m.queryIdx].pt for m in mm])*div/mag
   Z=np.float32([kb[m.trainIdx].pt for m in mm])/mag
   A,M=cv2.estimateAffinePartial2D(X,Z,method=cv2.RANSAC,ransacReprojThreshold=1.8)
   if A is None or not .025<np.hypot(A[0,0],A[1,0])<1.3:continue
   mask=M.ravel().astype(bool);n=mask.sum()
   mid=A[:,:2]@np.array([a.shape[1]/2,a.shape[0]/2])+A[:,2]
   if np.linalg.norm(mid-np.array([b.shape[1]/2,b.shape[0]/2]))>.10*b.shape[1]:continue
   span=np.ptp(X[mask],axis=0)/[a.shape[1],a.shape[0]]
   val=n*min(np.min(span),1)
   if best is None or val>best[0]:best=val,(int(n),1/np.hypot(A[0,0],A[1,0]),np.degrees(np.arctan2(A[1,0],A[0,0])),mid.tolist(),span.tolist())
 return best
if __name__=='__main__':
 cap=cv2.VideoCapture(str(d/'rockstar.mp4'))
 for a,b in [(4313,4336),(4044,4021)]:
  A=get(cap,a);B=get(cap,b)
  print(a,b,match(A,B),flush=True)
