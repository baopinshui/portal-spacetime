from encode import *
import cv2
import numpy as np
cv2.setNumThreads(2)
def resolve():
    dst=d/'fixed'
    dst.mkdir(exist_ok=True)
    for k in range(305):
        folder='fixed' if 86<=k<181 else 'resolved'
        src=d/folder/f'{k:03}.png'
        assert src.is_file() and src.stat().st_size>0,(k,folder)
        dest=dst/src.name
        if not dest.exists():os.link(src,dest)
        assert dest.samefile(src)
def inspect():
    video=cv2.VideoCapture(str(media/name))
    prev=None
    delta=[]
    for k in range(305):
        ok,frame=video.read()
        assert ok and frame.shape==(1080,1920,3),k
        q=cv2.resize(frame,(480,270),interpolation=cv2.INTER_AREA)
        assert np.mean(q)>35 and np.std(q)>30 and cv2.countNonZero(cv2.inRange(frame,(248,0,248),(255,8,255)))<4,k
        if prev is not None:delta.append(np.mean(cv2.absdiff(q,prev)))
        prev=q
    assert not video.read()[0]
    video.release()
    for a,b in [(1,85),(86,109),(110,179),(180,304)]:
        vals=delta[a-1:b]
        print(f'{a}-{b} step difference median={np.median(vals):.3f} max={np.max(vals):.3f} @ frame {a+np.argmax(vals)}')
    print('sampling changes',[(k,round(delta[k-1],3)) for k in [5,80,86,110,180,181]])
if __name__=='__main__':
    resolve()
    if not (media/name).exists():encode('fixed',True)
    inspect()
