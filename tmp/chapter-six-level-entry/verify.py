from pathlib import Path
import sys, json, gzip, re
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
from docx import Document

w=Path(__file__).resolve().parent
root=w.parents[1]; c=Path((w/'cachedir.txt').read_text('utf8'))
proof=c/'proof';proof.mkdir(exist_ok=True)
offsets=[150,187,410,534,620,941,1072,1395,1396,1503,1504,1648,1711,1762,1763,1787,1788,1880,1881,1974]
text=(w.parent/'chapter-six-axis-flight/proof.jsx').read_text('utf-8-sig')
text=re.sub(r'var frames=\[.*?\]','var frames='+json.dumps([80532+k for k in offsets]),text)
text=text.replace((w.parent/'chapter-six-axis-flight').as_posix(),proof.as_posix())
(w/'proof.jsx').write_text(text,'utf-8-sig')
if '--prepare' in sys.argv:sys.exit()
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import caps,starts,ends,lines,width,strip_brackets
rows=list(map(list,zip(starts,ends,caps)))
assert rows==json.loads((w/'expected.json').read_text('utf8')) and caps==lines and max(map(width,lines))<=30
full=[p.text for p in Document(root/'讲稿.docx').paragraphs]
assert full==json.loads((w/'expected-full.json').read_text('utf8')) and strip_brackets(''.join(full))==''.join(lines)
assert rows[291][0]==82036 and rows[292][0]==82320 and rows[292][1]==82507
src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
exec(src[src.index('def track_rows'):src.index('before=w/')])
T=4233600000
old=[r for r in track_rows(w/'on-close.prproj') if r[1] in ('VideoClipTrack','AudioClipTrack')]
installed=[r for r in track_rows(root/'剪辑/传送门.prproj') if r[1] in ('VideoClipTrack','AudioClipTrack')]
for a,b in [(82036,82320),(82320,82507)]:installed.remove(('传送门','VideoClipTrack','0','ClipItems',a*T,b*T))
assert old==installed
first=json.loads((c/'cache/full/scene.json').read_text('utf8'))
f=np.array(first['initial']['E'][2][1:]);to=np.array(first['axisTarget'])-first['eye']
assert f[1]==0 and abs(f@to-np.linalg.norm(to))<1e-12
route=json.loads((c/'route.json').read_text('utf8'));p=route['frames'];assert len(p)==471
borders=[i for i in range(1,len(p)) if p[i]['state']['chart']!=p[i-1]['state']['chart']]
assert len(borders)==3 and [p[i]['state']['chart'] for i in borders]==[0,1,0]
assert p[borders[0]]['state']['q'][0]<-5 and p[borders[2]]['state']['q'][0]>5
speed=lambda u:np.linalg.norm(u[1:])/u[0]
assert max(abs(speed(p[j]['U'])-.16) for j in [borders[1]-1,borders[2],470])<1e-7
assert p[0]['tau']>first['last']['tau'] and np.linalg.norm(np.array(p[0]['state']['q'])-first['last']['state']['q'])<.001
errors=[]
for k in offsets:
    src=c/('cache/delivery' if k<1504 else 'cache/refined-delivery')/f'f{k:04}.jpg'
    delta=abs(rgb(proof/f'pr-{80532+k}.png')-rgb(src)).mean()
    errors.append(delta);assert delta<4,(k,delta)
out=Image.new('RGB',(1200,450))
for i,k in enumerate([187,1503,1648,1763,1881,1974]):
    with Image.open(proof/f'pr-{80532+k}.png') as im:out.paste(im.resize((400,225),Image.Resampling.LANCZOS),(400*(i%3),225*(i//3)))
out.save(w/'PR画面对照.jpg',quality=93)
print('Frames verified',len(errors),'max error',round(max(errors),3),'transitions',borders,'in/out',speed(p[borders[1]-1]['U']),speed(p[-1]['U']))
