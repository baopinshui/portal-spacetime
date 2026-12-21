from pathlib import Path
import cv2,numpy as np
dir=Path('tmp/desk-color')
old=next(Path('剪辑/视频').glob('第一节_桌面俯视下降至近景.mp4'))
a=cv2.VideoCapture(str(old));b=cv2.VideoCapture(str(dir/'intro.mp4'))
for n in [0,311,650,715]:
 ims=[]
 for c in [a,b]:
  c.set(cv2.CAP_PROP_POS_FRAMES,n);ok,i=c.read();assert ok
  ims.append(cv2.resize(i,(512,288),interpolation=cv2.INTER_AREA))
 print(n,[(round(cv2.cvtColor(i,cv2.COLOR_BGR2HSV)[:,:,1].mean()),round(cv2.cvtColor(i,cv2.COLOR_BGR2GRAY).mean())) for i in ims])
 if n==650:cv2.imencode('.jpg',np.hstack(ims))[1].tofile(str(dir/'color-and-placement.jpg'))
