from pathlib import Path
import numpy as np, cv2 as cv
d=Path('tmp/desk-grid')
def scan(name,start,count):
 c=cv.VideoCapture(str(name)); assert c.isOpened();c.set(cv.CAP_PROP_POS_FRAMES,start)
 imgs=[];jump=[]
 for i in range(count):
  ok,v=c.read();assert ok
  a=cv.cvtColor(cv.resize(v,(720,405),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY).astype(np.int16)
  if len(imgs)>=2:
   # Isolated one-frame pulses: second temporal difference, in the two wire cages.
   p=imgs[-1];q=imgs[-2]; delta=np.minimum(abs(p-q),abs(p-a)) * ((p-q)*(np.sign(p-a))>0)
   jump.append([np.count_nonzero(delta[48:310,85:324]>18),np.count_nonzero(delta[48:310,405:665]>18)])
  imgs=(imgs+[a])[-2:]
 c.release()
 return np.array(jump)
for a,b in [(2710,2810),(2871,2901)]:
 old=scan('tmp/desk-depth/properties.mp4',a,b-a);new=scan(d/'tail.mp4',a-2250,b-a)
 print('range',a,b,'one-frame brightness pulses in each grid, old/new',old.sum(axis=0),new.sum(axis=0))
 assert new.sum()<.40*old.sum()
def video(name):
 c=cv.VideoCapture(str(name));assert c.isOpened()
 return c,[round(c.get(i)) for i in (3,4,5,7)]
a,ai=video('tmp/desk-depth/properties.mp4');b,bi=video(d/'master.mp4');assert ai==bi==[1920,1080,60,2901],(ai,bi)
for n in [0,1800,2248,2249]:
 for c in (a,b):c.set(cv.CAP_PROP_POS_FRAMES,n)
 ok1,v=a.read();ok2,w=b.read();assert ok1 and ok2 and np.array_equal(v,w)
b.set(cv.CAP_PROP_POS_FRAMES,2249)
_,v=b.read();_,w=b.read()
change=np.abs(cv.resize(v,(480,270)).astype(float)-cv.resize(w,(480,270))).mean()
assert change<4,change
print('prefix matches source, splice delta',change,'size/frame rate/count',bi)
