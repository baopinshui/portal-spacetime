from pathlib import Path
import cv2,numpy as np
d=Path('tmp/desk-soft-rim')
def inspect(path):
 cap=cv2.VideoCapture(str(path));cap.set(cv2.CAP_PROP_POS_FRAMES,149)
 old=None;res=[]
 for i in range(149,450):
  ok,im=cap.read()
  if not ok:break
  g=cv2.cvtColor(cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
  if old is not None:
   flow=cv2.calcOpticalFlowFarneback(g,old,None,.5,3,17,3,5,1.1,0)
   y,x=np.mgrid[:270,:480].astype(np.float32)
   pred=cv2.remap(old,x+flow[:,:,0],y+flow[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
   mask=(g>115)&(pred>115);mask[:24]=False;mask[-35:]=False;mask[:,:45]=False;mask[:,-45:]=False
   delta=np.abs(g.astype(float)-pred);res.append((int(np.sum((delta>12)&mask)),i+1124,round(float(np.mean(delta[mask])),3)))
  old=g
 cap.release()
 print(path.name,'most changed bright pixels', sorted(res,reverse=True)[:9])
 if res:np.save(d/(path.stem+'.npy'),np.array(res))
if __name__=='__main__':
 import sys
 for arg in sys.argv[1:]:inspect(Path(arg))
