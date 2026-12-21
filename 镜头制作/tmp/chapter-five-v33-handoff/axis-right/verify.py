from pathlib import Path
import json
import math
import time
from PIL import Image
import numpy as np

out = Path(__file__).resolve().parent
scene = out.parent
shared = scene.parent / 'chapter-five-markers/verify.py'
scope = {'__file__': str(shared)}
exec(shared.read_text('utf8').split('before=track_info(')[0], scope)
assert scope['track_info'](out/'before.prproj') == scope['track_info'](Path('剪辑/传送门.prproj'))
audit = json.loads((scene/'audit.json').read_text('utf8'))
def keyed(path):
    return {(v['k'], v['m']): v for v in json.loads(path.read_text('utf8'))}
old = keyed(out/'original-poses.json')
current = keyed(scene/'poses.json')
pivot = np.asarray(audit['pivot'])
old_pivot = np.array([-6.1,-.38,2.65])
shift = pivot-old_pivot
for key in [(38,0),(38,1),(159,0),(159,1),(160,0),(160,1),(252,0),(315,0)]:
    v = current[key]
    prev = old[key]
    assert np.allclose(np.subtract(v['center'],prev['center']), shift if key[1]==0 else 0, atol=1e-6)
    assert np.allclose(v['mouthU'],prev['mouthU']) and v['mix']==prev['mix']
    if key[0]>=252 or key[1]==1:
        assert np.allclose(v['eye'],prev['eye']) and np.allclose(v['forward'],prev['forward'])
v = current[252,0]
eye = np.array(v['eye'])
forward = np.array(v['forward'][1:])
right = np.cross(forward, [0,1,0])
right /= np.linalg.norm(right)
def horizontal(point):
    delta = point-eye
    return .5 + (right@delta)/(2*math.tan(math.radians(73)/2)*(forward@delta))
pixels = 1920*(horizontal(pivot)-horizontal(old_pivot))
assert abs(pixels/1920*731-90)<.1
assert abs(shift@forward)<1e-6 and shift[1]==0
def emission(t):
    lo,hi = t-40,t
    for _ in range(60):
        mid = (lo+hi)/2
        angle = .30/1.72*mid
        c = pivot+1.72*np.array([math.cos(angle),0,-math.sin(angle)])
        if mid+np.linalg.norm(c-eye)<t:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2
clock = dict(audit['clock'])
angle = math.degrees((emission(clock[audit['slowBegin']])-emission(clock[252]))*.30/1.72)
assert abs(angle-180)<1e-7
assert audit['glitchFrames']==38 and audit['slowRate']==.085
for k in [19,159,205,252,315,376,396,464,589,689]:
    def small(im):
        return np.asarray(im.convert('RGB').crop((0,0,1920,920)).resize((600,288)),dtype=float)
    for _ in range(60):
        try:
            with Image.open(out/f'pr-{k}.png') as im:
                pr = small(im)
            break
        except OSError:
            time.sleep(.25)
    else:
        raise IOError(k)
    with Image.open(scene/'delivery'/f'f{k:04d}.jpg') as im:
        err = abs(pr-small(im)).mean()
    assert err<4,(k,err)
print(f'Premiere samples verified. Axis moved {pixels:.1f}px at 1080p. Apparent turn {angle:.5f} degrees.')
