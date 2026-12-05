from pathlib import Path
import numpy as np,time
from PIL import Image
w=Path('C:/Users/bcy00/AppData/Local/Temp/portal-title-pause-20261203');prior=Path('C:/Users/bcy00/AppData/Local/Temp/portal-title-position-20261203')
def load(folder,fr):
    p=folder/(f'pr-{fr}.png' if folder==w else f'after-{fr}.png')
    for _ in range(40):
        if p.is_file():
            try:
                return np.asarray(Image.open(p).convert('RGB'))
            except OSError: pass
        time.sleep(.15)
    raise IOError(p)
full=load(prior,3176)
roi=[slice(330,400),slice(400,535),slice(535,635),slice(635,750)]
def white(im):
    return np.array([np.sum(im[y,630:1295,:].min(axis=2)>210) for y in roi])
ref=white(full);assert ref.min()>350
for fr,lines in [(3176,1),(3177,1),(3178,2),(3237,2),(3238,3),(3239,3),(3240,4)]:
    ratio=white(load(w,fr))/ref
    assert np.all(np.abs(ratio[:lines]-1)<.015) and np.all(ratio[lines:]==0),(fr,ratio)
    print(fr,lines,ratio.round(3))
delta=np.abs(load(w,3321).astype(np.int16)-load(prior,3277))
assert np.mean(delta)<.1, np.mean(delta)
print('post-move mean pixel difference',delta.mean())

