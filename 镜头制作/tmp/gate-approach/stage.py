from pathlib import Path
import cv2,numpy as np,shutil
d=Path('tmp/gate-approach');p=d/'master.mp4'
c=cv2.VideoCapture(str(p));assert tuple(round(c.get(i)) for i in (3,4,5,7))==(1920,1080,60,376)
old=cv2.VideoCapture('tmp/mat-sign/w-leaves/master.mp4');old.set(1,437);ok,im=old.read();assert ok
def image(f):return cv2.resize(f,(480,270),interpolation=cv2.INTER_AREA).astype('float32')
prev=image(im);cut=None;scores=[]
for k in range(376):
 ok,im=c.read();assert ok;im=image(im);diff=np.abs(im-prev).mean()
 if k==0:cut=diff
 else:scores.append(diff)
 prev=im
print('cut / maximum interframe mean differences',cut,max(scores));assert cut<1.0 and max(scores)<6
c.release();old.release()
dest=Path('剪辑/视频/绿板署名/第二节_立体门与跑道靠拢_推近.mp4');assert not dest.exists();shutil.copy2(p,dest)
