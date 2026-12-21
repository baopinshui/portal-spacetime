from pathlib import Path
import json,cv2,numpy as np
d=Path(__file__).resolve().parent
def rows(name):
 return json.loads((d/name).read_text('utf-8-sig').splitlines()[0])['value']['#value'].split(' / ')[4].splitlines()
before,after=rows('before.txt'),rows('after.txt')
changed=[(a,b) for a,b in zip(before,after) if a!=b]
assert len(before)==len(after) and len(changed)==1
a,b=changed[0]; assert a.split('|')[:6]==b.split('|')[:6]==['0','20604','21490','0','886','1'] and '斜俯机位分屏' in b
s=Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig');exec(s.replace('tmp/chapter-two','tmp/crossing-camera'))
def small(p):
 im=cv2.imdecode(np.fromfile(p,dtype='uint8'),1)
 return cv2.resize(im,(384,216),interpolation=cv2.INTER_AREA)
def compare(a,b):
 return float(np.abs(a.astype(float)-b.astype(float))[:170].mean())
frames=[20603,20604,20844,20916,21163,21489]
imgs=[small(d/f'pr{f}.png') for f in frames]
errors=[compare(im,small(d/f'f{f-20604:04}.jpg')) for im,f in zip(imgs[1:],frames[1:])]
print('native cut',compare(*imgs[:2]),'native-source',errors)
assert max(errors)<10 and compare(*imgs[:2])<7
cv2.imencode('.jpg',np.vstack([np.hstack(imgs[:3]),np.hstack(imgs[3:])]))[1].tofile(d/'timeline.jpg')
