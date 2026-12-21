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
cuts=[72404, 72564, 73094]
for a,b in zip(cuts,cuts[1:]):
    found=[x for x in v1 if x[:4]==tuple(str(n*T) for n in (a,b,0,b-a))]
    assert len(found)==1,(a,b)
    v1.remove(found[0])
assert before==after,'Other timeline tracks changed'
def read(file):
    with Image.open(file) as im:
        assert im.size==(1920,1080)
        return np.asarray(im.convert('RGB').crop((0,0,1920,910)).resize((640,303),Image.Resampling.LANCZOS),dtype=float)
for k in [-1, 0, 4, 12, 18, 19, 31, 38, 159, 160, 205, 252, 315, 379, 399, 464, 589, 689]:
    ref=(w.parent/'chapter-five-comoving-charts/delivery/f1215.jpg') if k==-1 else (w/'delivery'/f'f{k:04d}.jpg')
    mae=np.abs(read(ref)-read(w/f'pr-{k}.png')).mean()
    assert mae<4,(k,mae)
    print('Premiere frame',k,'MAE',round(mae,2))

cap=[(int(item[0])//T,int(item[1])//T) for item in before['传送门','CaptionDataClipTrack','0','ClipItems']]
assert (72404,72564) in cap and (72564,72868) in cap
assert all(b<=72868 or a>=73094 for a,b in cap)
assert any(a==73094 for a,b in cap)
with Image.open(w/'pr-690.png') as resumed:
    assert (np.asarray(resumed.convert('L'))[860:]>170).sum()>100
import json
audit=json.loads((w/'audit.json').read_text('utf8'))
assert audit['settings']['doppler'] and audit['settings']['colorShift'] and audit['settings']['rayMix']==0 and audit['markers']==6
ts=dict(audit['clock'])
end=audit['slowEnd']
assert abs((ts[689]-ts[end])*60/(689-end)/audit['physicalSecondsPerFilmSecond']-audit['slowRate'])<1e-10
print('Verified optical mode, six attached markers, slow-motion rate and the live caption gap.')
poses=json.loads((w/'poses.json').read_text('utf8'))
for k in (38,159,160):
    both=[r for r in poses if r['k']==k]
    assert len(both)==2
    for v in both:
        assert np.allclose(np.subtract(v['eye'],v['center']),[0,14.4,0]) and np.allclose(v['velocity'],v['mouthU'])
        assert np.allclose(v['forward'],[0,0,-1,0]) and v['mix']==1
ray=[v['mix'] for v in poses if v['m']==0 and 160<=v['k']<=252]
assert len(ray)>=6 and ray[0]==1 and ray[-1]==0 and all(a>b for a,b in zip(ray,ray[1:]))
assert all(v['brightness'] and v['color'] and v['radiometry']==1-v['mix'] for v in poses)
print('Verified both comoving overhead cameras, continuous ray transition and null-ray finish.')
