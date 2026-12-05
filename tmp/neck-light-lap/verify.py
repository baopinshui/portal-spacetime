from pathlib import Path
import cv2,numpy as np,json,re
d=Path('tmp/neck-light-lap')
jobs=json.loads((d/'jobs.json').read_text('utf8'))
def rows(n):return set(json.loads((d/n).read_text('utf-8-sig').splitlines()[0])['value']['#value'].split(' / ')[4].splitlines())
a,b=rows('before.txt'),rows('after.txt')
assert len(a-b)==len(b-a)==5
assert {tuple(x.split("|")[:6]) for x in a-b}=={tuple(x.split("|")[:6]) for x in b-a}
for a,b_,name in jobs:
 assert any(x.startswith(f'0|{a}|{b_}|0|{b_-a}|1|') and x.endswith(name+'.mp4') for x in b)
exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').replace('tmp/chapter-two','tmp/neck-light-lap'))
def small(p):
 return cv2.resize(cv2.imdecode(np.fromfile(p,dtype=np.uint8),1),(480,270),interpolation=cv2.INTER_AREA)
def error(x,y):return round(float(np.abs(x[:214].astype(float)-y[:214].astype(float)).mean()),2)
frames=[23638, 23639, 23808, 23925, 23978, 24170, 24322, 24547, 24665, 24805, 24905, 24962]
for n in frames[1:]:
 e=error(small(d/f'pr{n}.png'),small(d/'final3'/('f%04d.jpg'%(n-23335))));print(n,e);assert e<8
e=error(small(d/f'pr{frames[0]}.png'),small(d/f'pr{frames[1]}.png'));print('entry',e);assert e<6
notes=json.loads((d/'final3'/'preview-data.json').read_text('utf8'))
pts={o['n']:np.array(o['point']) for o in notes}
assert np.linalg.norm(pts[473]-pts[987])<1e-5 and pts[590][0]<-1.5 and pts[835][0]>2 and pts[727][1]<-.15
print('light starts/returns',pts[473],pts[987])
for folder in ('rim-orbit-sequence','neck-light-lap'):
 s=(Path('tmp')/folder/'left.js').read_text('utf-8-sig')
 path=np.array(json.loads(re.search(r'const travel=(\[.*?\]);',s)[1]));print(folder,'frames turning round rim',np.sum((path>2)&(path<2+np.pi*.18)))
assert notes[-1]['chart']==0 and np.linalg.norm(np.array(notes[-1]['q'])-np.array(notes[-2]['q']))<1e-7
