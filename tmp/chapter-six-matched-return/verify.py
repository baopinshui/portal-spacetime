import gzip
import json
import sys
import xml.etree.ElementTree as E

import numpy as np
from PIL import Image
from render import cache, film, flat, one, w

shared = w.parent/'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions

source = (shared/'verify.py').read_text('utf8')
exec(source[source.index('def track_rows'):source.index('before=w/')])
before, after = w/'before.prproj', film.project/'传送门.prproj'
assert track_rows(before)==track_rows(after) and captions(before)==captions(after)

def route(directory):
    return json.loads((directory/'route.json').read_text())['frames']

previous, original, new = map(route,[one,film.prev,cache])
assert previous[0] == new[0] and len(new) == 670
dt = (original[-1]['T'] - new[0]['T'])/(len(new)-1)
assert np.max(abs(np.diff([p['T'] for p in new])-dt)) < 1e-6
assert np.allclose(new[-1]['state']['q'],original[-1]['state']['q'],atol=1e-8,rtol=0)
assert np.allclose(new[-1]['E'],original[-1]['E'],atol=1e-8,rtol=0)
assert abs(new[-1]['phi']-original[-1]['phi']) < 1e-8

exports = sorted((cache/'program').glob('pr-*.png'))
assert len(exports) >= 20
for native in exports:
    k = int(native.stem[3:])-film.start
    expected = cache/'composite'/f'f{k:04}.jpg'
    error = abs(rgb(native)-rgb(expected)).mean()
    assert error < 4,(k,error)
assert np.abs(rgb(exports[0])-rgb(flat/'f0555.jpg')).mean() < 4

# Compare the actual sequence frame to the accelerated edit, including the exit view.
def left(image):
    with Image.open(image) as im:
        return np.asarray(im.convert('RGB').crop((0,0,954,920)).resize((477,460)),float)

reference = cache.parent/'portal-ch6-surface-camera/composite/f0669.jpg'
error = abs(left(exports[-1])-left(reference)).mean()
old_error = abs(left(one/'composite/f0669.jpg')-left(reference)).mean()
assert error < 4 and error < old_error/5,(error,old_error)
print(f'{len(exports)} Premiere frames, rate {60*dt:.9f}, mean final-view error {error:.2f}/255 (1x {old_error:.2f}/255)')
