from pathlib import Path
import numpy as np,cv2 as cv
d=Path('tmp/desk-grid')
c=cv.VideoCapture('tmp/desk-depth/properties.mp4')
prev=None;report=[]
for n in range(2901):
 ok,p=c.read();assert ok
 v=cv.resize(cv.cvtColor(p,cv.COLOR_BGR2GRAY),(480,270),interpolation=cv.INTER_AREA).astype('f')
 if prev is not None:
  diff=np.abs(prev-v)[25:230,30:450]
  report.append([n,np.mean(diff),np.count_nonzero(diff>22)])
 prev=v
np.save(d/'old.npy',report)
a=np.array(report)
for lo,hi in [(0,150),(150,650),(650,1250),(1250,1820),(1820,2350),(2350,2480),(2480,2630),(2630,2901)]:
 b=a[(a[:,0]>=lo)&(a[:,0]<hi)];print(lo,hi,np.round(np.percentile(b[:,1],[50,95,100]),2),b[np.argsort(-b[:,1])[:3],:2].tolist(),flush=True)
