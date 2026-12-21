from pathlib import Path
import os,cv2 as cv,numpy as np,json
d=Path('tmp/seam-audit');refs=['3f5910d8-dbee-48b2-bad2-df80a11487dd','3d5485d9-0ccc-46c0-9fd6-d01a155ee8ad']
paths=['第一节_桌面上的传送门性质_侧视网格.mp4','第一节_半柱面展平与红线_孔沿平滑.mp4']
for j,(id,name,ns) in enumerate(zip(refs,paths,[range(690,1250,15),range(390,821,10)])):
 src=cv.imdecode(np.fromfile(Path(os.environ['TEMP'])/f'codex-clipboard-{id}.png',dtype=np.uint8),0)
 sift=cv.SIFT_create(nfeatures=1000);matcher=cv.BFMatcher();v=cv.VideoCapture(str(Path('剪辑/视频')/name))
 im=cv.resize(src,None,fx=.65,fy=.65);aa,ad=sift.detectAndCompute(im,None)
 def match(k):
  v.set(1,k);ok,b=v.read();assert ok
  bb,bd=sift.detectAndCompute(cv.resize(cv.cvtColor(b,cv.COLOR_BGR2GRAY),(960,540)),None)
  if bd is None:return (0,100,k,None)
  good=[m for m,n in matcher.knnMatch(ad,bd,k=2) if m.distance<.75*n.distance]
  if len(good)<5:return (0,100,k,None)
  x=np.float32([aa[m.queryIdx].pt for m in good])/.65;y=np.float32([bb[m.trainIdx].pt for m in good])*2
  A,M=cv.estimateAffinePartial2D(x,y,ransacReprojThreshold=3)
  if A is None:return(0,100,k,None)
  err=np.linalg.norm(x@A[:,:2].T+A[:,2]-y,axis=1)
  return (int((err<2).sum()),np.median(err[M[:,0]>0]),k,A.tolist())
 coarse=sorted((match(k) for k in ns),reverse=True);n=coarse[0][2];best=max((match(k) for k in range(max(0,n-14),min(int(v.get(7)),n+15))),key=lambda r:r[0]);print(j,best,flush=True)
 _,_,n,A=best;v.set(1,n);ok,b=v.read();cv.imencode('.png',b)[1].tofile(str(d/f'old{j}.png'));(d/f'map{j}.json').write_text(json.dumps(dict(n=n,A=A)))
