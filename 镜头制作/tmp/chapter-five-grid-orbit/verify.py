from pathlib import Path
from PIL import Image
import numpy as np

w=Path(__file__).resolve().parent
v=w.parent/'chapter-five-markers/verify.py'
ns={'__file__':str(v)}
exec(v.read_text('utf8').split('before=track_info(')[0],ns)
before,after=[ns['track_info'](p) for p in [w/'before.prproj',Path('剪辑/传送门.prproj')]]
v1=('传送门','VideoClipTrack','0','ClipItems')
T=4233600000
added=[c for c in after[v1] if c[0]==str(62445*T) and c[1]==str(63856*T)]
assert len(added)==1
after[v1].remove(added[0])
assert after==before
def crop(path):
    with Image.open(path) as im:
        return np.asarray(im.convert('RGB').crop((0,0,1920,900)).resize((640,300),Image.Resampling.LANCZOS),dtype=np.float32)
for i in [-1,0,145,290,291,690,1230,1700,1701]:
    ref=w/'delivery'/f'f{i:04d}.jpg' if i>=0 else w.parent/'chapter-five-tangent-hold/delivery/f0133.jpg'
    error=np.abs(crop(ref)-crop(w/f'pr-{i}.png')).mean()
    print('PR sample',i,round(float(error),2))
    assert error<5
