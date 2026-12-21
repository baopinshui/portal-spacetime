"""Inspect the encoded deliveries, including the two seconds around coincidence."""
from pathlib import Path
import cv2
import numpy as np
import sys

here=Path(__file__).parent.resolve()
cv2.setNumThreads(1)
for c in sys.argv[1:] or ['1.5','299792458']:
    m=next(here.parent.glob('对称自穿_5倍速_*_'+c+'米每秒.mp4'))
    v=cv2.VideoCapture(str(m))
    assert v.isOpened()
    assert v.get(cv2.CAP_PROP_FPS)==60 and v.get(cv2.CAP_PROP_FRAME_COUNT)==1200
    print(m.name,v.get(cv2.CAP_PROP_FPS),m.stat().st_size,flush=True)
    a=[];prev=None;means=[];change=[];black=[]
    while True:
        ok,x=v.read()
        if not ok:break
        i=len(means)
        assert x.shape==(1080,1920,3)
        y=cv2.resize(x,(384,216),interpolation=cv2.INTER_AREA)
        if i in (0,88,145,190,193,236,275,330,372,430,494,600,720,800,960,1199):
            a.append(y)
        if prev is not None:change.append(float(np.mean(cv2.absdiff(prev,y))))
        means.append(float(y.mean()))
        if y.max()<30:black.append(i)
        prev=y
    v.release()
    assert len(means)==1200 and not black
    print('Frames',len(means),'max differences',[(int(j+1),round(change[j],3)) for j in np.argsort(change)[::-1][:10]],
        'post-move mean differences',[round(float(np.mean(change[372+i:372+i+180])),3) for i in range(0,828,180)], flush=True)
    print('isolated jumps',[(i+1,round(d,2)) for i,d in enumerate(change) if d>max(.5,3.0*np.median(change[max(i-6,0):i+7]))][:15],flush=True)
    cv2.imencode('.jpg',np.vstack([np.hstack(a[i:i+4]) for i in range(0,16,4)]),[cv2.IMWRITE_JPEG_QUALITY,95])[1].tofile(str(here/('check-'+c+'.jpg')))
