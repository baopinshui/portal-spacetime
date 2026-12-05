from pathlib import Path
import cv2, numpy as np,shutil
d=Path('tmp/desk-halves');outs=['第一节_形状无关性插片_深绿背景.mp4','第一节_观察者与门面位置_双半柱面.mp4']
for name,frames,dst in zip(['insert','paper'],[411,602],outs):
 p=d/(name+'.mp4');v=cv2.VideoCapture(str(p));assert [round(v.get(i)) for i in [7,3,4,5]]==[frames,1920,1080,60]
 for k in [0,frames//2,frames-1]:v.set(1,k);ok,img=v.read();assert ok
 v.release();out=Path('剪辑/视频')/dst;assert not out.exists();shutil.copy2(p,out)

