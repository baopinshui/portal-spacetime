from pathlib import Path
from PIL import Image
import numpy as np,time
d=Path('tmp/metric-time')
def frame(i):
 p=d/f'baseline-pr{i}.png'
 for _ in range(55):
  try:return np.asarray(Image.open(p).convert('L'))
  except OSError:time.sleep(.2)
 raise IOError(p)
for k,(x0,y0,x1,y1) in [(13583,(395,238,663,292)),(13591,(1707,177,1845,232))]:
 prev=frame(k-1)[y0:y1,x0:x1];cur=frame(k)[y0:y1,x0:x1]
 for im in [prev,cur]:assert (im>175).sum()>130
 m1=prev>180;m2=cur>180
 shifts={j:int((m1[5:-5]^np.roll(m2,j,axis=0)[5:-5]).sum()) for j in range(-3,4)}
 print(k,'optimal shift',min(shifts,key=shifts.get),'rows')
 assert min(shifts,key=shifts.get)==0
