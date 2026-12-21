import cv2
import numpy as np
from pathlib import Path
from encode import d,media,name
from montage import montage
cv2.setNumThreads(2)
def png(f):
    a=cv2.imdecode(np.fromfile(d/f,dtype=np.uint8),cv2.IMREAD_COLOR)
    assert a.shape==(1080,1920,3)
    return a
def compare(a,b):
    return cv2.absdiff(a,b).mean()
video=cv2.VideoCapture(str(media/name))
wanted={int(f.stem.split('-')[1]) for f in d.glob('orbitpr-*.png')}
assert {128331,128332,128417,128418,128636,128637}.issubset(wanted)
for k in range(305):
    assert video.grab()
    t=128332+k
    if t in wanted:
        ok,q=video.retrieve()
        assert ok
        a=png(f'orbitpr-{t}.png')
        raw=png(f'fixed/{k:03d}.png')
        lim=950 if k<86 else 1080
        err=compare(raw[:lim],a[:lim])
        print(t,'reference vs PR',round(err,3),'decoder vs PR',round(compare(q[:lim],a[:lim]),3))
        assert err<8,t
video.release()
for t,f in [(128331,'orig'),(128637,'bd')]:
    print(t,'unchanged neighbors',compare(png(f'{f}-{t}.png'),png(f'orbitpr-{t}.png')))
for t in (128417,128418):
    a=png(f'bd-{t}.png')
    b=png(f'orbitpr-{t}.png')
    print(t,'caption reference and matched pixels',np.sum(np.min(a[980:],2)>200),np.sum((np.min(a[980:],2)>200)&(np.min(b[980:],2)>180)))
print('first cut excluding captions',compare(png('orbitpr-128331.png')[:968],png('orbitpr-128332.png')[:968]))
montage([d/f'orbitpr-{k}.png' for k in sorted(wanted)],d/'fixed-premiere.jpg',400,3)
