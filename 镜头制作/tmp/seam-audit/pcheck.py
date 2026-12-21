from pathlib import Path
import numpy as np,cv2 as cv,os
d=Path('tmp/seam-audit');r=cv.imdecode(np.fromfile(Path(os.environ['TEMP'])/'codex-clipboard-3d5485d9-0ccc-46c0-9fd6-d01a155ee8ad.png',dtype=np.uint8),1)
# Compare the four white panel corners, using the unobscured outside contour.
def corners(im):
 b,g,r=cv.split(im.astype('int16'));m=np.uint8((r>160)&(g>162)&(b>135)&(abs(r-g)<25)&(r-b<50))*255
 cs=cv.findContours(m,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
 for c in sorted(cs,key=cv.contourArea,reverse=True)[:3]:
  hull=cv.convexHull(c);p=cv.approxPolyDP(hull,.014*cv.arcLength(hull,True),True).reshape(-1,2)
  if len(p)==4:
   p=p[np.argsort(p[:,1])];return np.r_[p[:2][np.argsort(p[:2,0])],p[2:][np.argsort(p[2:,0])]].astype(float)
a=corners(r);print(a)
v=cv.VideoCapture('tmp/desk-develop/part1.mp4');scores=[];v.set(1,600)
for k in range(600,821):
 ok,b=v.read();p=corners(b)
 if p is not None:
  ac=a-a.mean(axis=0);pc=p-p.mean(axis=0);s=np.sum(ac*pc)/np.sum(ac*ac);off=(p-s*a).mean(axis=0);err=np.mean((s*a+off-p)**2)
  scores.append((err,k,s,*off))
print(sorted(scores)[:4]);n=sorted(scores)[0][1];err,k,s,ox,oy=sorted(scores)[0]
# Visually compare the narrow centre region on final flattened frames.
frames=[]
for name in ['base','cpu','d3d','nomsaa']:
 im=cv.imdecode(np.fromfile(d/'paper'/f'{name}1944.png',dtype=np.uint8),1);p=corners(im)
 x=(p[0]+p[1])/2;y=(p[2]+p[3])/2
 roi=im[int(x[1])+10:int(y[1])-7,int(x[0])-32:int(x[0])+42];frames.append(cv.resize(roi,(160,480)))
out=np.concatenate(frames,axis=1);cv.imencode('.png',out)[1].tofile(str(d/'paper-test.png'))
