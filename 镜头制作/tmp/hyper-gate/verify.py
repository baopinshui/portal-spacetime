from pathlib import Path
import cv2, numpy as np
p=Path('tmp/hyper-gate'); first=p/'master.mp4'
old=next(Path('剪辑/视频').glob('*回到桌面曲面_60p.mp4'))
def cap(path):
 c=cv2.VideoCapture(str(path)); assert c.isOpened(),path; return c
def small(f): return cv2.resize(f,(256,144),interpolation=cv2.INTER_AREA).astype(float)
c=cap(first); prior=cap(old)
assert (c.get(3),c.get(4),c.get(5),c.get(7))==(1920.,1080.,60.,510.)
prior.set(cv2.CAP_PROP_POS_FRAMES,388); ok,tail=prior.read(); assert ok; prior.release()
diff=[];last=small(tail); preview=[]
for i in range(510):
 ok,f=c.read(); assert ok,i
 if i in [170,477]: preview.append(cv2.resize(f,(640,360),interpolation=cv2.INTER_AREA))
 cur=small(f);diff.append(float(np.mean(abs(cur-last))));last=cur
assert not c.read()[0];c.release()
print('1080p60, frames:',len(diff),'join MAE:',round(diff[0],3),'peak interframe MAE:',round(max(diff[1:]),3),'at',np.argmax(diff[1:])+1)
cv2.imencode('.jpg',np.hstack(preview))[1].tofile(p/'曲面与传送门.jpg')
