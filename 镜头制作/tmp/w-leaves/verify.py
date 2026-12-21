from pathlib import Path
import cv2,numpy as np
d=Path('tmp/w-leaves');v=cv2.VideoCapture(str(d/'master.mp4'))
assert (v.get(3),v.get(4),v.get(5),v.get(7))==(1920,1080,60,438)
old=cv2.VideoCapture('tmp/gate-paper-fade/return.mp4');old.set(1,119);ok,last=old.read();assert ok
def small(im):return cv2.resize(im,(320,180),interpolation=cv2.INTER_AREA).astype(float)
last=small(last);delta=[];magenta=[];thumbs=[]
for k in range(438):
 ok,frame=v.read();assert ok,k
 f=small(frame);delta.append(abs(f-last).mean());last=f
 b,g,r=cv2.split(frame); magenta.append(int(np.count_nonzero((r>190)&(b>160)&(g<65))))
 if k in [82,141,220,310,430]:thumbs.append(cv2.resize(frame,(384,216),interpolation=cv2.INTER_AREA))
 if k in [217,218,219,220,221,222]:
  cv2.imwrite(str(d/f'encoded-rim-{k}.png'),frame[210:400,362:683])
assert not v.read()[0]
print('438 frames, 60p. Join MAE',delta[0], 'peak pairwise MAE',max(delta),np.argmax(delta),'peak diagnostic pixels',max(magenta),np.argmax(magenta))
assert delta[0]<3 and max(magenta)<10
cv2.imencode('.jpg',np.hstack(thumbs),[cv2.IMWRITE_JPEG_QUALITY,92])[1].tofile(d/'旋转与剖切.jpg')
