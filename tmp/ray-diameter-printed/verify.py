from pathlib import Path
import json,cv2,numpy as np
d=Path(__file__).resolve().parent
def rows(name):
 return json.loads((d/name).read_text('utf-8-sig').splitlines()[0])['value']['#value'].split(' / ')[4].splitlines()
before,after=rows('before.txt'),rows('after.txt')
added=[row for row in after if row not in before]
assert len(added)==1 and [row for row in after if row!=added[0]]==before
assert added[0].split('|')[:6]==['0','22458','22961','0','503','1']
s=Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig');exec(s.replace('tmp/chapter-two','tmp/ray-diameter-printed'))
def small(p):
 im=cv2.imdecode(np.fromfile(p,dtype='uint8'),1)
 return cv2.resize(im,(384,216),interpolation=cv2.INTER_AREA)
def compare(a,b):
 return float(np.abs(a.astype(float)-b.astype(float))[:170].mean())
frames=[22458,22683,22858,22960]
imgs=[small(d/f'pr{f}.png') for f in frames]
errors=[compare(im,small(d/f'f{f-22458:04}.jpg')) for im,f in zip(imgs,frames)]
print('Native PR frame check:',errors)
assert max(errors)<10

assert compare(small(d/'pr22457.png'),imgs[0])<5
cv2.imencode('.jpg',np.hstack([imgs[0],imgs[2],imgs[-1]]))[1].tofile(d/'timeline.jpg')

cv2.imencode('.jpg',cv2.resize(cv2.imdecode(np.fromfile(d/'pr22960.png',dtype='uint8'),1),(960,540),interpolation=cv2.INTER_AREA))[1].tofile(d/'finished.jpg')
