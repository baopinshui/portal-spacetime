from pathlib import Path
import cv2 as cv,numpy as np,math
d=Path('tmp/desk-construction')
def frame(c,n):
 c.set(cv.CAP_PROP_POS_FRAMES,n);ok,p=c.read();assert ok
 return cv.resize(p,(960,540),interpolation=cv.INTER_AREA)
v=cv.VideoCapture(str(d/'sequence.mp4'));prev=cv.VideoCapture('tmp/desk-hypercube/sequence.mp4')
assert [round(v.get(i)) for i in (3,4,5,7)]==[1920,1080,60,1124]
a,b=frame(prev,833),frame(v,0)
delta=np.abs(a.astype('f')-b).mean();print('seam RGB',delta);assert delta<2.6
def ink(p):
 b,g,r=cv.split(p.astype('f'));return ((r>120)&(r-g>75)&(r-b>74)&(g<112))
for n in (843,1038,1123):
 p=frame(v,n);m=ink(p);print('frame',n,'red in central region',m[70:470,200:790].sum())
 if n==1123:
  print('two halves',m[118:220,230:610].sum(),m[270:455,310:770].sum())
  assert m[118:220,230:610].sum()>5 and m[270:455,310:770].sum()>5
s=Path('tmp/desk-construction/desk.html').read_text(encoding='utf8')
assert 'crossingHalf(' not in s
# x = slope*sigma+offset for the entire trace, and the full cylindrical part stays between x=+-R.
h=.41;R=1.55;dx=.64*math.pi*h
print('angle to transverse',math.degrees(math.atan(.64)),'cylinder x endpoints',-dx/2,dx/2)
assert dx/2<R
