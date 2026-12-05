import cv2,numpy as np
from pathlib import Path
cv2.setNumThreads(2)
d=Path('tmp/chapter-five-switch')
def get(c,k):
 c.set(1,k);ok,f=c.read();return cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
def match(a,b):
 H,W=a.shape; center=(b.shape[1]//2,b.shape[0]//2)
 scores=[]
 for deg in range(-180,180,3):
  # Warp the close-up into a square in the wide frame, retaining its full silhouette.
  for ratio in np.geomspace(8,42,36):
   L=int(np.ceil(np.hypot(W,H)/ratio))+4
   w=W/ratio;h=H/ratio
   src=cv2.resize(a,(max(1,round(w)),max(1,round(h))),interpolation=cv2.INTER_AREA)
   sy,sx=src.shape;M=cv2.getRotationMatrix2D(((sx-1)/2,(sy-1)/2),deg,1)
   M[:,2]+=[(L-sx)/2,(L-sy)/2]
   sm=cv2.warpAffine(src,M,(L,L));mask=cv2.warpAffine(np.ones(src.shape,np.uint8)*255,M,(L,L))
   mask=(mask>247).astype(np.float32);t=sm.astype(np.float32);N=mask.sum()
   t-=np.sum(t*mask)/N;t*=mask;norm=np.linalg.norm(t)
   cx,cy=center;sz=L//2
   B=b[cy-sz-8:cy-sz+L+9,cx-sz-8:cx-sz+L+9].astype(np.float32)
   num=cv2.matchTemplate(B,t,cv2.TM_CCORR);s=cv2.matchTemplate(B,mask,cv2.TM_CCORR);ss=cv2.matchTemplate(B*B,mask,cv2.TM_CCORR)
   score=num/np.maximum(1.,norm*np.sqrt(np.maximum(1.,ss-s*s/N)))
   yy,xx=np.unravel_index(np.argmax(score),score.shape)
   scores.append((float(score[yy,xx]),round(ratio,2),deg,int(xx)-8,int(yy)-8))
 return sorted(scores,reverse=True)[:5]
if __name__=='__main__':
 c=cv2.VideoCapture(str(d/'rockstar.mp4'))
 for a,b in [(4290,4313),(3888,3910)]:
  print(a,b,match(get(c,a),get(c,b)),flush=True)
