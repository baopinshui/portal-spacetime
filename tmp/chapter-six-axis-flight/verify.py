from pathlib import Path
import gzip,xml.etree.ElementTree as E
import sys,json,re
from PIL import Image
import numpy as np
from compose import edge
w=Path(__file__).resolve().parent;root=w.parents[1];prev=w.parent/'chapter-six-intuition';start=80532
src=(prev/'verify.py').read_text('utf8')
exec(src[src.index('def track_rows'):src.index('before=w/')])
sys.path.insert(0,str(prev))
from captions import captions
offsets=[-1,0,35,71,150,187,285,410,461,462,481,498,519,533,534,542,543,560,620,740,781,782,907,941,960,1071,1072,1140,1250,1395]
s=(w.parent/'chapter-six-camera-mark/proof.jsx').read_text('utf-8-sig')
(w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]',f'var frames={[start+k for k in offsets]}',s.replace('chapter-six-camera-mark',w.name)),'utf-8-sig')
if '--prepare' in sys.argv:sys.exit()
before=w/'before.prproj';after=root/'剪辑/传送门.prproj';cap=captions(after)
assert captions(before)==cap;rows=track_rows(after)
for a,b in [(81604,81928)]:
 rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
 assert any((a,b)==x[:2] for x in cap)
assert rows==track_rows(before)
audit=json.loads((w/'cache/full/scene.json').read_text('utf8'))
assert audit['mode']=='free' and audit['entry']==560 and audit['ratio']<.02
eye=np.array(audit['eye']);target=np.array(audit['axisTarget']);q=target-eye
assert np.linalg.norm(np.cross(q,audit['initial']['E'][2][1:]))<1.e-10
assert np.dot(q,audit['initial']['E'][2][1:])>0
assert abs(audit['entrySpeed']-.2527968670920426)<1.e-7
assert audit['last']['tau']>audit['target']['tau']
errors=[]
for k in offsets:
 path=(w/'cache/delivery'/f'f{k:04d}.jpg') if k>=0 else w.parent/'chapter-six-checkered/delivery/f0633.jpg'
 f=w/f'pr-{start+k}.png'
 err=abs(rgb(f)-rgb(path)).mean();errors.append(err);assert err<5,(k,err)
 if k in (71,187,461,462,481,498,519):
  col=edge(k);raw=np.asarray(Image.open(path).convert('RGB'),float)[10:890,col-2:col+2]
  assert np.abs(np.median(raw,axis=0)-[245,245,240]).max()<4,(k,raw.mean(axis=0))
assert edge(462)==960 and edge(534)==1920
print('Program frames',len(offsets),'max error',round(max(errors),3),'unchanged captions',len(cap),'relative speed',round(audit['ratio']*100,3),'%')
