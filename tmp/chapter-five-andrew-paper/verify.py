from pathlib import Path
import time
import cv2
import numpy as np
from PIL import Image

w=Path(__file__).resolve().parent
root=w.parents[1]
old=w.parent/'chapter-five-grid-orbit'
capns={'__file__':str(w.parent/'chapter-five-markers/verify.py')}
exec(Path(capns['__file__']).read_text('utf8').split('before=track_info(')[0],capns)
before,after=[capns['track_info'](p) for p in (w/'before.prproj',root/'剪辑/传送门.prproj')]
T=4233600000
v2=('传送门','VideoClipTrack','1','ClipItems')
added=[x for x in after[v2] if x[0]==str(63487*T) and x[1]==str(63856*T)]
assert len(added)==1
after[v2].remove(added[0]);assert after==before

def image(path):
    for i in range(50):
        try:
            with Image.open(path) as im:return np.asarray(im.convert('RGB'))
        except OSError:
            time.sleep(.20)
    raise IOError(path)
def deviation(a,b):
    a=cv2.resize(a,(640,300),interpolation=cv2.INTER_AREA).astype(float)
    b=cv2.resize(b,(640,300),interpolation=cv2.INTER_AREA).astype(float)
    return np.abs(a-b).mean()
for n in [395,500,612,632,718,801,940,1041]:
    actual=image(w/f'pr-{n}.png')[:900]
    expected=image(w/'delivery'/f'f{n:04d}.jpg')[:900]
    err=deviation(actual,expected)
    assert err<5,(n,err)
for n in (0,1410):
    err=deviation(image(w/f'pr-{n}.png')[:900],image(old/'delivery'/f'f{n+291:04d}.jpg')[:900])
    assert err<5,(n,err)
for n,name,offset in [(203,'第五节_andrewglez原文_插值度规缓滚.mp4',0),
                      (1110,'第五节_andrewglez原始测地线演示_慢放.mp4',1042),
                      (1266,'第五节_andrewglez原始测地线演示_慢放.mp4',1042),
                      (1302,'第五节_andrewglez原始测地线演示_慢放.mp4',1042)]:
    cap=cv2.VideoCapture(str(root/'剪辑/视频'/name))
    cap.set(cv2.CAP_PROP_POS_FRAMES,n-offset);ok,frame=cap.read();cap.release();assert ok
    err=deviation(image(w/f'pr-{n}.png')[107:973,311:1609],frame[:,:,::-1])
    assert err<3,(n,err)
print('Verified timeline, sharp paper, 1298 × 866 PDF and original movie, and restored doors on the last frame.')
