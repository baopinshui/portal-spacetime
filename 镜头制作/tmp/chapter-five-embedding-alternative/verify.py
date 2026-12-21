from pathlib import Path
import numpy as np
from PIL import Image
import gzip
from lxml import etree as ET

w=Path(__file__).resolve().parent
base=w.parent/'chapter-five-markers/verify.py'
env={'__file__':str(base)}
exec(base.read_text('utf8').split('before=track_info(')[0],env)
track_info=env['track_info']
project=Path('剪辑/传送门.prproj')
before=track_info(w/'before.prproj')
after=track_info(project)
v1=after['传送门','VideoClipTrack','0','ClipItems']
T=4233600000
cuts=[69855, 70055, 70385, 70780, 71188]
for a,b in zip(cuts,cuts[1:]):
    found=[x for x in v1 if x[:4]==tuple(str(n*T) for n in (a,b,0,b-a))]
    assert len(found)==1,(a,b)
    v1.remove(found[0])
assert before==after,'Other timeline tracks changed'
def read(file):
    with Image.open(file) as im:
        assert im.size==(1920,1080)
        return np.asarray(im.convert('RGB').crop((0,0,1920,910)).resize((640,303),Image.Resampling.LANCZOS),dtype=float)
for k in [-1, 0, 24, 52, 135, 199, 236, 285, 458, 529, 560, 930, 1269, 1332]:
    ref=(w.parent/'chapter-five-dirac-gates/delivery/f1032.jpg') if k==-1 else (w/'delivery'/f'f{k:04d}.jpg')
    mae=np.abs(read(ref)-read(w/f'pr-{k}.png')).mean()
    assert mae<4,(k,mae)
    print('Premiere frame',k,'MAE',round(mae,2))
