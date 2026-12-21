import cv2, numpy as np, math
from pathlib import Path
d=Path('tmp/chapter-five-switch')
def inspect(file,lo,hi):
 c=cv2.VideoCapture(str(d/(file+'.mp4')));c.set(1,lo);last=None;stats=[]
 for k in range(lo,hi+1):
  ok,f=c.read()
  if not ok:break
  gray=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
  sm=cv2.resize(gray,(160,90),interpolation=cv2.INTER_AREA).astype('float32')
  if last is not None:stats.append((k,float(np.abs(sm-last).mean()),round(gray.mean()),int(cv2.Laplacian(gray,cv2.CV_64F).var())))
  last=sm
 print(file,lo,[(k,round(diff),mean,sharp) for k,diff,mean,sharp in stats if diff>17])
for a,b in [(3850,3960),(3990,4065),(4250,4360),(4384,4443)]:inspect('rockstar',a,b)
inspect('switch-xbox',175,269)
