from pathlib import Path
import cv2,numpy as np,subprocess as sp,imageio_ffmpeg
from PIL import Image
r=Path('tmp/chapter-float');dst=Path('剪辑/视频')
original=dst/'第一节_惯性传送门与嵌入构造_浮动线稿.mov';new=r/'第一节_惯性传送门与嵌入构造_怀表.mov'
c=cv2.VideoCapture(str(new));assert tuple(round(c.get(i)) for i in (3,4,5,7))==(1920,1080,60,221);c.release()
ff=imageio_ffmpeg.get_ffmpeg_exe()
def read(f,k):
 raw=sp.check_output([ff,'-loglevel','error','-ss',str(k/60),'-i',str(f),'-frames:v','1','-pix_fmt','rgba','-f','rawvideo','pipe:1'])
 return np.frombuffer(raw,dtype=np.uint8).reshape((1080,1920,4))
for k in (0,16,90,159,220):
 a,b=read(original,k),read(new,k)
 assert abs(a[:,:,3].astype(float)-b[:,:,3]).mean()<.25
 d=np.max(np.abs(a.astype(np.int16)-b),axis=2)
 if k in (0,16,220):assert np.mean(d)<.6
 else:
  assert np.count_nonzero(d[28:270,1540:1870]>10)>600 and d[280:,:].mean()<.1
 if k==159:
  Image.fromarray(b[:,:,:3]).resize((960,540),Image.Resampling.LANCZOS).save(r/'finished.jpg',quality=94)
assert not (dst/new.name).exists()
new.rename(dst/new.name)
print('221 frames; alpha, title and transitions verified')
