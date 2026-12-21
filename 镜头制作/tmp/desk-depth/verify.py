import cv2,numpy as np,sys
from pathlib import Path
d=Path('tmp/desk-depth')
def openclip(name,n):
 cap=cv2.VideoCapture(str(d/name)); assert cap.isOpened(),name
 size=[round(cap.get(i)) for i in (3,4,5,7)]
 assert size==[1920,1080,60,n],size
 def frame(k):
  cap.set(cv2.CAP_PROP_POS_FRAMES,k)
  ok,p=cap.read();assert ok,(name,k)
  return cv2.resize(p,(480,270),interpolation=cv2.INTER_AREA)
 return frame
a=openclip('intro.mp4',716);b=openclip('properties.mp4',2901)
ims=[a(714),a(715),b(0),b(1),b(2)]
changes=[np.abs(q.astype(float)-p).mean() for p,q in zip(ims,ims[1:])]
assert changes[1]<max(1.35,2*(changes[0]+changes[2])/2),changes
assert b(2900).std()>18
print('1080p60; 716 + 2901 frames; consecutive-frame delta:',[round(k,3) for k in changes])

