from pathlib import Path
import cv2,numpy as np,json,re
d=Path('tmp/rim-orbit-sequence')
jobs=json.loads((d/'jobs.json').read_text('utf8'))
def rows(n):return set(json.loads((d/n).read_text('utf-8-sig').splitlines()[0])['value']['#value'].split(' / ')[4].splitlines())
a,b=rows('before.txt'),rows('after.txt')
assert not a-b and len(b-a)==6
for a,b_,name in jobs:
 assert any(x.startswith(f'0|{a}|{b_}|0|{b_-a}|1|') and x.endswith(name+'.mp4') for x in b)
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').replace('tmp/chapter-two','tmp/rim-orbit-sequence'))
def small(p):
 return cv2.resize(cv2.imdecode(np.fromfile(p,dtype=np.uint8),1),(480,270),interpolation=cv2.INTER_AREA)
def error(x,y):return round(float(np.abs(x[:214].astype(float)-y[:214].astype(float)).mean()),2)
frames=[23335,23638,23785,23845,24030,24339,24590,24715,24815,24962]
for n in frames:
 e=error(small(d/f'pr{n}.png'),small(d/'final3'/('f%04d.jpg'%(n-23335)))); print('PR',n,e);assert e<8
e=error(small(d/'pr23334.png'),small(d/'pr23335.png'));print('entry',e);assert e<6
notes=json.loads((d/'final3'/'preview-data.json').read_text())
orbit=next(p for p in notes if p['n']==720)
assert orbit['chart']==1 and orbit['q']==[0,0,0] and orbit['center'][1]==2 and orbit['center'][2]<.025
print('orbit: cap traversals / closure residual',orbit['center'][1:])
assert any(p['chart']==3 for p in notes) and any(p['chart']==2 for p in notes) and notes[-1]['chart']==0
assert min(x['fov'] for x in notes)<.05 and notes[-1]['fov']>96.99
