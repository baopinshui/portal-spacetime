import cv2 as cv,numpy as np,sys
from pathlib import Path
frames=sorted(Path('frames',sys.argv[1]).glob('*.png'))
def read(p):
 a=cv.imread(str(p))
 c,l,boxes,centers=cv.connectedComponentsWithStats(cv.inRange(a,(115,0,125),(255,180,255)))
 print(p.name,'max',a.max((0,1)),boxes[1:10,:4].tolist())
 return cv.resize(a,(480,270),interpolation=cv.INTER_AREA)
v=[read(p) for p in frames]
while len(v)%3:v.append(np.zeros_like(v[0]))
if v: cv.imwrite(sys.argv[1]+'-map.png',np.vstack([np.hstack(v[i:i+3]) for i in range(0,len(v),3)]))
