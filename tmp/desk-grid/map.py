import cv2 as cv,numpy as np
from pathlib import Path
d=Path('tmp/desk-grid')
for part,src,start in [('old','tmp/desk-depth/properties.mp4',2710),('new',str(d/'tail.mp4'),460)]:
 c=cv.VideoCapture(src);c.set(cv.CAP_PROP_POS_FRAMES,start);v=[];acc=np.zeros((405,720),'f')
 for i in range(100):
  _,p=c.read();p=cv.resize(p,(720,405),interpolation=cv.INTER_AREA);a=cv.cvtColor(p,cv.COLOR_BGR2GRAY).astype('f')
  if i==38:base=p.copy()
  if len(v)>=2:
   y,x=v;delta=np.minimum(abs(x-y),abs(x-a))*((x-y)*np.sign(x-a)>0); acc+=delta>18
  v=(v+[a])[-2:]
 print(part,np.unravel_index(acc.argmax(),acc.shape),acc.max())
 heat=cv.applyColorMap(np.uint8(np.clip(acc*8,0,255)),cv.COLORMAP_INFERNO);out=np.vstack([base,cv.addWeighted(base,.48,heat,.72,0)]);cv.imencode('.jpg',out)[1].tofile(str(d/(part+'-pulses.jpg')))
