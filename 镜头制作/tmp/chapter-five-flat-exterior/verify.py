from pathlib import Path
from time import sleep

import numpy as np
from PIL import Image

w=Path(__file__).resolve().parent
template=w.parent/'chapter-five-markers/verify.py'
ns={'__file__':str(template)}
exec(template.read_text('utf8').split('before=track_info(')[0],ns)
before=ns['track_info'](w/'before.prproj')
after=ns['track_info'](Path('剪辑/传送门.prproj'))
key=('传送门','VideoClipTrack','0','ClipItems')
ticks=4233600000
intervals=[(63856,64121),(64121,64386),(64386,64586)]
for a,b in intervals:
    found=[c for c in after[key] if (c[0],c[1])==(str(a*ticks),str(b*ticks))]
    assert len(found)==1,(a,b,found)
    after[key].remove(found[0])
assert before==after,'Unexpected sequence change outside inserted shots'

def read(p):
    for _ in range(30):
        try:
            with Image.open(p) as im:
                assert im.size==(1920,1080),im.size
                return np.asarray(im.convert('RGB').crop((0,0,1920,900)).resize((640,300),Image.Resampling.LANCZOS),dtype=np.float32)
        except OSError:
            sleep(.5)
    raise IOError(p)

for f in [-1,0,264,265,350,387,416,465,520,530,585,665,729]:
    ref=(w.parent/'chapter-five-andrew-paper/pr-1410.png') if f==-1 else w/'delivery'/f'f{f:04d}.jpg'
    err=np.abs(read(w/f'pr-{f}.png')-read(ref)).mean()
    assert err<5,(f,err)
    print(f,round(float(err),3))
print('Checked all three edits and 13 Premiere frames.')
