from pathlib import Path
from time import sleep
import cv2
import numpy as np
from PIL import Image

w = Path(__file__).resolve().parent
prev = w.parent/'chapter-five-winding-motion'
template = w.parent/'chapter-five-markers/verify.py'
env = {'__file__': str(template)}
exec(template.read_text('utf8').split('before=track_info(')[0],env)
track_info = env['track_info']
assert track_info(w/'before.prproj') == track_info(Path('剪辑/传送门.prproj'))

def read(path):
    for _ in range(50):
        try:
            with Image.open(path) as im:
                assert im.size==(1920,1080)
                return np.asarray(im.convert('RGB'))
        except OSError:
            sleep(.2)
    raise OSError(path)

for k in [1113,1114,1150,1186,1341,1561]:
    source = read(w/'delivery'/f'f{k:04d}.jpg')
    old = read(prev/'delivery'/f'f{k:04d}.jpg')
    zone = slice(None) if k<=1114 else slice(964,None)
    error = np.abs(source[:,zone].astype(float)-old[:,zone]).mean()
    assert error<.35,(k,error)
    proof = read(w/f'pr-{k}.png')
    error = np.abs(cv2.resize(proof[:910],(640,303),interpolation=cv2.INTER_AREA).astype(float)-
                   cv2.resize(source[:910],(640,303),interpolation=cv2.INTER_AREA)).mean()
    assert error<4,(k,error)
    print(k,round(error,2))

final = read(w/'delivery/f1186.jpg')[:,:958].copy()
hsv = cv2.cvtColor(final,cv2.COLOR_RGB2HSV)
mask = cv2.inRange(hsv,(17,115,210),(38,255,255))
_,_,stats,_ = cv2.connectedComponentsWithStats(mask)
x,y,width,height,area = max(stats[1:],key=lambda r:r[4])
print('A rim',x,y,width,height,round(width/960*100,1),'%')
assert 925<=width<=954 and x>2 and x+width<956,(x,width)
