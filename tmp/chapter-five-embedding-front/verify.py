from pathlib import Path
import numpy as np
from PIL import Image
from time import sleep

w=Path(__file__).resolve().parent
prior=w.parent/'chapter-five-inline-question'
template=w.parent/'chapter-five-markers/verify.py'
environment={'__file__':str(template)}
exec(template.read_text('utf8').split('before=track_info(')[0],environment)
tracks=environment['track_info']
before=tracks(w/'before.prproj')
after=tracks(Path('剪辑/传送门.prproj'))
clips=after['传送门','VideoClipTrack','0','ClipItems']
cuts=[66044,66309]
for a,b in zip(cuts,cuts[1:]):
    matching=[c for c in clips if (c[0],c[1])==(str(a*4233600000),str(b*4233600000))]
    assert len(matching)==1
    clips.remove(matching[0])
assert before==after

def pixels(file):
    for _ in range(30):
        try:
            with Image.open(file) as im:
                assert im.size==(1920,1080)
                return np.asarray(im.convert('RGB').crop((0,0,1920,910)).resize((640,303),Image.Resampling.LANCZOS),dtype=np.float32)
        except OSError:sleep(.3)
    raise IOError(file)
for f in [-1, 0, 12, 40, 63, 100, 152, 210, 264]:
    ref=prior/'pr-238.png' if f==-1 else w/'delivery'/f'f{f:04d}.jpg'
    error=np.abs(pixels(w/f'pr-{f}.png')-pixels(ref)).mean()
    print(f,round(float(error),2))
    assert error<4
