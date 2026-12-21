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
cuts=(68123,68822)
for a,b in zip(cuts,cuts[1:]):
    found=[x for x in v1 if x[:4]==tuple(str(n*T) for n in (a,b,0,b-a))]
    assert len(found)==1,(a,b)
    v1.remove(found[0])
assert before==after,'Other timeline tracks changed'
def read(file):
    with Image.open(file) as im:
        assert im.size==(1920,1080)
        return np.asarray(im.convert('RGB').crop((0,0,1920,910)).resize((640,303),Image.Resampling.LANCZOS),dtype=float)
for k in [195,222,251,277,423,598,778,950]:
    ref=(w.parent/'chapter-five-embedding-front/delivery/f0264.jpg') if k==-1 else (w/'delivery'/f'f{k:04d}.jpg')
    import time
    for attempt in range(80):
        try:
            got=read(w/f'pr-{k}.png');break
        except OSError:time.sleep(.25)
    else:raise RuntimeError(k)
    mae=np.abs(read(ref)-got).mean()
    assert mae<4,(k,mae)
    print('Premiere frame',k,'MAE',round(mae,2))
