from pathlib import Path
import json,sys,gzip,xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw

w=Path(__file__).resolve().parent;scene=w.parent;root=w.parents[2];track=root/'剪辑/传送门.prproj'
sys.path.insert(0,str(root/'tmp/chapter-six-intuition'))
from captions import captions
before=captions(w/'before-caption.prproj')
index=before.index((111251,111438,'此处，颜色标识相对位移大小。'))
before[index]=(111251,111438,'此处，颜色标识应变大小。')
assert captions(track)==before
src=(root/'tmp/chapter-six-intuition/verify.py').read_text('utf8')
defs=dict(gzip=gzip,E=ET);exec(src[src.index('def track_rows'):src.index('def rgb(')],defs)
assert defs['track_rows'](track)==defs['track_rows'](w/'before-caption.prproj')
cfg=json.loads((scene/'strain-flight/scene.json').read_text());old=json.loads((scene/'flight/scene.json').read_text())
assert cfg['worldline']==old['worldline'] and .1720<cfg['range']<.1721
files=sorted(w.glob('PR-*.png'));assert len(files)==7
errors=[]
for f in files:
    n=int(f.stem[3:]);s=Image.open(scene/'strain-flight'/f'f{n-109404:04d}.png').convert('RGBA')
    if n>=111263:s.alpha_composite(Image.open(scene/'strain-legend.png'),(42,32))
    a=Image.open(f).convert('RGB');s=s.convert('RGB')
    def patch(im,box):return np.array(im.crop(box).resize((360,170),Image.Resampling.BOX),float)
    for box in [(0,180,1920,916),(35,24,375,146)]:
        error=np.abs(patch(a,box)-patch(s,box)).mean()
        assert error<4.4,(f.name,box,error)
        errors.append(error)
out=Image.new('RGB',(1440,270))
for j,k in enumerate([110880,111012,111278]):
    out.paste(Image.open(w/f'PR-{k}.png').convert('RGB').resize((480,270),Image.Resampling.LANCZOS),(480*j,0))
out.save(w/'应变着色_PR实帧.jpg',quality=94)
print('Verified',len(repr(before)), 'bytes of caption records,',len(files),'Premiere frames and full clip timings. Max pixel error',round(max(errors),2))
