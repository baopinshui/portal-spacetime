import cv2,numpy as np
from pathlib import Path
r=Path('tmp/pacing-0353')
def first_last(file, start, count):
    cap=cv2.VideoCapture(str(file))
    assert [round(cap.get(i)) for i in (3,4,5)]==[1920,1080,60]
    if count: assert round(cap.get(7))==count
    cap.set(0 if False else cv2.CAP_PROP_POS_FRAMES,start)
    changes=[]
    head=old=None
    for i in range(count or 1):
        ok,f=cap.read()
        assert ok,(file,i)
        f=cv2.resize(f,(320,180),interpolation=cv2.INTER_AREA).astype(float)
        if head is None: head=f
        if old is not None: changes.append(abs(old-f).mean())
        old=f
    cap.release()
    if changes: print(file.parent.name,count,'peak adjacent delta',round(max(changes),2), 'frame',np.argmax(changes)+1)
    return head,old
orig,_=first_last(next(Path('剪辑/视频').glob('*完整曲面与*句末渐隐.mp4')),270,0)
a,b=first_last(r/'orbit/fixed.mp4',0,396)
c,d=first_last(r/'observers/fixed.mp4',0,541)
for name,l,m in [('in',orig,a),('join',b,c)]:
    print(name,abs(l-m).mean())
    assert abs(l-m).mean()<3.0
