from pathlib import Path
import cv2,numpy as np
from PIL import Image
d=Path('tmp/paper-grid')
def get(p,n):
 v=cv2.VideoCapture(str(p));assert v.isOpened(),p;v.set(1,n);ok,im=v.read();v.release();assert ok;return im
def save(p,a):cv2.imencode('.jpg',a,[1,96])[1].tofile(str(p))
old={'fold':'第一节_折纸构造与孔内跟拍_舒缓版_接缝修正.mp4','observers':'第一节_静态观者与三速同时出发.mp4'}
out=[]
for k,frame in [('fold',561),('observers',185),('observers',422)]:
 a=get(Path('剪辑/视频')/old[k],frame);b=get(d/k/'fixed.mp4',frame)
 out.append(np.hstack([cv2.resize(x,(520,293),interpolation=cv2.INTER_AREA) for x in (a,b)]))
save(d/'网格同帧对照.jpg',np.vstack(out))
