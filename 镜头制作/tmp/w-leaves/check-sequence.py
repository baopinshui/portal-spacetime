from pathlib import Path
import cv2,numpy as np
p=Path('tmp/w-leaves')
c=cv2.VideoCapture(str(p/'master.mp4')); old=cv2.VideoCapture('tmp/w-sweep/master.mp4')
preview=[]
for j in (0,27,51,71,99):
 c.set(1,j);ok,f=c.read(); assert ok;preview.append(cv2.resize(f,(384,216),interpolation=cv2.INTER_AREA))
cv2.imencode('.jpg',np.hstack(preview))[1].tofile(str(p/'薄片横向展开.jpg'))
for j in (220,312,437):
 c.set(1,j);old.set(1,j);ok,a=c.read();ok2,b=old.read();assert ok and ok2
 drift=cv2.absdiff(a,b).mean()
 print('existing later shot',j,round(drift,2));assert drift<3
