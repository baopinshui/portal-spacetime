from pathlib import Path
import json,sys,re,gzip,xml.etree.ElementTree as E
from PIL import Image
import numpy as np
w=Path(__file__).resolve().parent;root=w.parents[1];prev=w.parent/'chapter-six-intuition';start=80532
src=(prev/'verify.py').read_text('utf8')
exec(src[src.index('def track_rows'):src.index('before=w/')])
sys.path.insert(0,str(prev))
from captions import captions
ofs=[-1,0,16,43,70,103,153,186,187,260,277,285,296,312,345,367,420,501,542]
s=(w.parent/'chapter-six-checkered/proof.jsx').read_text('utf-8-sig')
(w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]',f'var frames={[start+k for k in ofs]}',s.replace('chapter-six-checkered',w.name)),'utf-8-sig')
left=json.loads((w/'cache/left/scene.json').read_text('utf8'))
assert left['mode']=='free' and left['actual']==[960,1080]
assert left['last']['state']['chart']==0 and np.allclose(left['last']['state']['q'],left['eye']) and np.allclose(left['last']['U'],[1,0,0,0])
assert abs(left['last']['T']-(left['t0']+542/60))<1e-8
p=w.parent/'chapter-six-checkered/delivery/f0633.jpg'
initial=float(abs(rgb(w/'cache/delivery/f0000.jpg')-rgb(p)).mean())
assert initial<1,initial
if '--prepare' in sys.argv:print('Native free observer; exact opening',initial);sys.exit()
before=w/'before.prproj';after=root/'剪辑/传送门.prproj';rows=track_rows(after);cap=captions(after);assert captions(before)==cap
for a,b in [(80532,80719),(80719,81075)]:
 assert ('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000) in rows
 assert any((a,b)==x[:2] for x in cap)
assert rows==track_rows(before)
errs=[]
for k in ofs:
 exp=p if k<0 else w/'cache/delivery'/f'f{k:04d}.jpg'
 err=abs(rgb(w/f'pr-{start+k}.png')-rgb(exp)).mean()
 errs.append(err);assert err<5,(k,err)
print('Verified',len(errs),'Premiere frames, max mean error',round(max(errs),3),'and',len(cap),'captions')
