from pathlib import Path
import math
import json
import time
from PIL import Image
import numpy as np

w=Path(__file__).resolve().parent
src=w.parent
shared=w.parents[1]/'chapter-five-markers/verify.py'
ns={'__file__':str(shared)}
exec(shared.read_text('utf8').split('before=track_info(')[0],ns)
assert ns['track_info'](w/'before.prproj')==ns['track_info'](Path('剪辑/传送门.prproj'))
audit=json.loads((src/'audit.json').read_text('utf8'))
poses=json.loads((src/'poses.json').read_text('utf8'))
ts=dict(audit['clock'])
assert audit['glitchFrames']==38 and audit['cutFrame']==19 and audit['slowBegin']==379
assert abs(ts[379]-ts[252]-(379-252)*audit['physicalSecondsPerFilmSecond']/60)<1e-9
assert abs((ts[689]-ts[399])*60/(689-399)/audit['physicalSecondsPerFilmSecond']-.085)<1e-9
pose={r['k']:r for r in poses if r['m']==0 and r['k']>=252}
eye=pose[252]['eye']
assert all(np.allclose(s['eye'],eye) and np.allclose(s['forward'],pose[252]['forward']) and s['mix']==0 for s in pose.values())
def apparent_phase(k):
    t=ts[k];lo,hi=t-50,t;omega=.30/1.72
    for _ in range(50):
        emission=(lo+hi)/2
        center=[-6.10+1.72*math.cos(omega*emission),-.38,2.65-1.72*math.sin(omega*emission)]
        if emission+math.dist(eye,center)>t:hi=emission
        else:lo=emission
    return omega*(lo+hi)/2
angle=math.degrees(apparent_phase(379)-apparent_phase(252))
assert 180<=angle<181,angle
def small(im):return np.asarray(im.convert('RGB').crop((0,0,1920,910)).resize((600,284),Image.Resampling.LANCZOS),float)
for k in [-1,0,4,12,18,19,31,38,159,160,205,252,315,379,399,464,589,689]:
    for _ in range(60):
        try:
            with Image.open(w/f'pr-{k}.png') as im:pixel=small(im)
            break
        except OSError:time.sleep(.25)
    else:raise IOError(k)
    f=src/'delivery'/f'f{k:04d}.jpg' if k>=0 else w.parents[1]/'chapter-five-comoving-charts/delivery/f1215.jpg'
    with Image.open(f) as im:err=np.abs(small(im)-pixel).mean()
    assert err<4,(k,err)
with Image.open(w/'pr-690.png') as im:assert (np.asarray(im.convert('L'))[860:]>170).sum()>100
print('Verified PR frames, unchanged audio/caption/edit boundaries, glitch (38 frames), normal-speed apparent rotation',round(angle,3),'degrees, and 8.5% slow motion to the end of the caption gap.')
