from pathlib import Path
import cv2,numpy as np,json
d=Path('tmp/steady-plane-passage')
def rows(n):return set(json.loads((d/n).read_text('utf-8-sig').splitlines()[0])['value']['#value'].split(' / ')[4].splitlines())
a,b=rows('before.txt'),rows('after.txt')
assert len(a-b)==len(b-a)==2
assert {tuple(x.split('|')[:6]) for x in a-b}=={tuple(x.split('|')[:6]) for x in b-a}
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').replace('tmp/chapter-two','tmp/steady-plane-passage'))
def small(p):return cv2.resize(cv2.imdecode(np.fromfile(p,dtype=np.uint8),1),(480,270),interpolation=cv2.INTER_AREA)
def err(x,y):return round(float(np.abs(x[:215].astype(float)-y[:215]).mean()),2)
for n in [22458,22636,22670,22785,22960,22961,23014,23052,23148,23185,23334]:
 native=small(d/f'pr{n}.png');render=small(d/'final3'/('f%04d.jpg'%(n-22458)));e=err(native,render);print(n,e);assert e<7
for n in [22458,22961]:
 e=err(small(d/f'pr{n-1}.png'),small(d/f'pr{n}.png'));print('cut',n,e);assert e<7
