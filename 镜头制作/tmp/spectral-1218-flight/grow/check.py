from pathlib import Path
import numpy as np
import cv2, sys, json
here=Path(__file__).parent.resolve()
cv2.setNumThreads(1)
checks={599,600,601,1004,1255,1920}
for c in sys.argv[1:]:
    m=next(here.parent.glob('自穿后放大_*_'+c+'米每秒.mp4'))
    v=cv2.VideoCapture(str(m))
    assert v.isOpened()
    assert v.get(cv2.CAP_PROP_FPS)==60 and v.get(cv2.CAP_PROP_FRAME_COUNT)==2040
    print(m.name,v.get(cv2.CAP_PROP_FPS),m.stat().st_size,flush=True)
    a=[];prev=None;means=[];changed=[];edges=[];black=[];skips=[]
    while True:
        ok,x=v.read()
        if not ok:break
        i=len(means)
        assert x.shape==(1080,1920,3)
        y=cv2.resize(x,(480,270),interpolation=cv2.INTER_AREA)
        if i in (0,360,598,601,780,1004,1230,1320,1450,1570,1670,1740,1780,1850,1920,2039):
            a.append(y)
        if prev is not None:
            d=float(np.mean(cv2.absdiff(prev,y)))
            changed.append(d)
            if d<.001:skips.append(i)
            if i in checks:edges.append((i,round(d,4)))
        means.append(float(y.mean()))
        if y.max()<30:black.append(i)
        prev=y
    v.release()
    assert len(means)==2040 and not black
    print('cuts',edges,'max changes',[(int(j+1),round(changed[j],3)) for j in np.argsort(changed)[::-1][:12]],'frozen',skips[:10],'range',min(means),max(means),flush=True)
    for i,d in enumerate(changed):
        if i>850 and d>max(.6,np.median(changed[max(i-8,0):i+9])*2.1):
            print('watch',i+1,d,flush=True)
    cv2.imencode('.jpg',np.vstack([np.hstack(a[i:i+4]) for i in range(0,16,4)]),[cv2.IMWRITE_JPEG_QUALITY,95])[1].tofile(str(here/('check-'+c+'.jpg')))

