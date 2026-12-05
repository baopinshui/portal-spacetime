from pathlib import Path
import numpy as np
from PIL import Image

w=Path(__file__).resolve().parent
helper=w.parent/'chapter-five-markers/verify.py'
ns={'__file__':str(helper)}
exec(helper.read_text('utf8').split('before=track_info(')[0],ns)
assert ns['track_info'](w/'before.prproj')==ns['track_info'](Path('剪辑/传送门.prproj'))
for n in [0, 5, 12, 22, 24, 160, 238]:
    def pixels(p):
        with Image.open(p) as im:
            return np.array(im.convert('RGB').crop((0,0,1920,910)).resize((640,303),Image.Resampling.LANCZOS),dtype=float)
    frame=w/f'pr-{n}.png'
    wanted=pixels(w/'delivery'/f'f{n:04d}.jpg')
    error=np.abs(pixels(frame)-wanted).mean()
    print(n,round(error,3))
    assert error<4
for n in (24,):
    with Image.open(w/f'pr-{n}.png') as im:
        im.convert('RGB').resize((730,411),Image.Resampling.LANCZOS).save(w/f'preview-{n}.png')
