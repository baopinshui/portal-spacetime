"""Append the 10 s retreat to the original video without re-encoding."""
from pathlib import Path
import subprocess as sp
import cv2
import numpy as np
import imageio_ffmpeg
import os

here=Path(__file__).resolve().parent
os.chdir(here)
ff=imageio_ffmpeg.get_ffmpeg_exe()
root=here.parent
first=root/'对称自穿_5倍速_低光速_1.5米每秒.mp4'
tail=root/'对称自穿_后撤续段_20倍速_低光速_1.5米每秒.mp4'
whole=root/'对称自穿_含后撤_30秒_低光速_1.5米每秒.mp4'
part=here/'retreat.mp4'
def verify(m,n):
    cap=cv2.VideoCapture(str(m))
    assert cap.isOpened()
    assert (cap.get(cv2.CAP_PROP_FPS),cap.get(cv2.CAP_PROP_FRAME_COUNT),cap.get(cv2.CAP_PROP_FRAME_WIDTH),cap.get(cv2.CAP_PROP_FRAME_HEIGHT))==(60,n,1920,1080)
    return cap
if part.exists():
    verify(part,600).release()
    part.replace(tail)
files=[first,tail]
for m,n in zip(files,[1200,600]):
    verify(m,n).release()
manifest=''.join("file 'file:"+p.as_posix()+"'\n" for p in files)
sp.run([ff,'-v','error','-f','concat','-safe','0','-protocol_whitelist','file,pipe','-i','pipe:0','-map','0:v:0','-c:v','copy','-movflags','+faststart','-y',str(whole)],input=manifest.encode('utf8'),check=True)
cv2.setNumThreads(1)
cap=verify(whole,1800)
grid=[];diff=[];last=None;corners={}
for i in range(1800):
    ok,x=cap.read()
    assert ok
    y=cv2.resize(x,(384,216),interpolation=cv2.INTER_AREA)
    assert y.max()>20
    if i in [1199,1200,1214,1226,1240,1255,1278,1320,1368,1440,1530,1620,1680,1720,1775,1799]:
        grid.append(y)
    if i in [0,1199,1200,1799]:corners[i]=x
    if last is not None: diff.append(float(np.mean(cv2.absdiff(last,y))))
    last=y
assert not cap.read()[0]
cap.release()
for m,n,off in [(first,1200,0),(tail,600,1200)]:
    v=verify(m,n)
    for j in [0,n-1]:
        v.set(cv2.CAP_PROP_POS_FRAMES,j)
        ok,x=v.read()
        assert ok and np.array_equal(x,corners[j+off])
    v.release()
print('Original and tail first + last frames match. Durations 20+10 = 30s. Frames 1200+600=1800.',flush=True)
print('Join frame deltas',np.round(diff[1196:1206],4),'tail peak, frame',max(diff[1199:]),1200+np.argmax(diff[1199:]),flush=True)
print('Isolated jumps',[(i+1,round(d,3)) for i,d in enumerate(diff) if i>=1198 and d>max(.5,3*np.median(diff[i-6:i+7]))],flush=True)
cv2.imencode('.jpg',np.vstack([np.hstack(grid[i:i+4]) for i in range(0,16,4)]),[cv2.IMWRITE_JPEG_QUALITY,95])[1].tofile(str(here/'check-joined.jpg'))
