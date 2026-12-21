from pathlib import Path
import cv2,numpy as np
p=Path('tmp/gate-paper-fade'); cap=cv2.VideoCapture(str(p/'return.mp4'))
assert (cap.get(3),cap.get(4),cap.get(5),cap.get(7))==(1920,1080,60,120)
old=cv2.VideoCapture('tmp/chapter-two-retime/return.mp4')
tiles=[]
for i in range(120):
 a,frame=cap.read()
 b,last=old.read()
 assert a and b
 if i in (0,119):
  delta=cv2.absdiff(frame,last).mean();print('endpoint',i,delta);assert delta<2
 if i in (0,28,52,78,119):tiles.append(cv2.resize(frame,(272,153),interpolation=cv2.INTER_AREA))
assert not cap.read()[0]
cv2.imwrite(str(p/'review.jpg'),np.concatenate(tiles,1))
