from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2,numpy as np,subprocess as sp,imageio_ffmpeg
r=Path('tmp/paper-collapse')
mov=next(Path('tmp/stress21/manim').rglob('PortalStress.mov'))
out=Path('剪辑/视频')
stages=[(459,737,'第一节_2+1d静能密度_色标居中'),(737,1292,'第一节_空间网格持续内流')]
def info(file):
 c=cv2.VideoCapture(str(file)); vals=tuple(round(c.get(i)) for i in (3,4,5,7));c.release();return vals
assert info(r/'flow-grid.mp4')==(1920,1080,60,833)
def compose(stage):
 a,b,name=stage
 f=r/(name+'.mp4')
 inputs=['-i',str(r/'flow-grid.mp4'),'-i',str(mov)]
 if a==737:
  assert info(r/'clean-tail.mp4')==(1920,1080,60,405)
  inputs += ['-i',str(r/'clean-tail.mp4'),'-framerate','60','-loop','1','-i',str(r/'cross.png')]
  graph=('[0:v]trim=start_frame=278:end_frame=428,setpts=PTS-STARTPTS[entry];'
         '[2:v]setpts=PTS-STARTPTS[clear];'
         '[3:v]format=rgba,fade=t=in:s=0:n=36:alpha=1[mark];'
         '[clear][mark]overlay=1030:360:shortest=1:format=yuv420[marked];'
         '[entry][marked]concat=n=2:v=1:a=0[plate];')
 else:
  graph='[0:v]trim=start_frame=0:end_frame=278,setpts=PTS-STARTPTS[plate];'
 graph+=(f'[1:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuva444p[text];'
        '[plate][text]overlay=0:0:format=yuv444:eof_action=pass,format=yuv420p')
 sp.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y',*inputs,'-filter_complex',graph,'-an','-frames:v',str(b-a),'-r','60','-c:v','libx264','-threads','6','-preset','fast','-crf','15','-color_range','tv','-color_trc','bt709','-colorspace','bt709','-color_primaries','bt709','-movflags','+faststart',str(f)],check=True)
 assert info(f)==(1920,1080,60,b-a)
 return f
import sys
if '--check-encoded' in sys.argv:
 fs=[r/(name+'.mp4') for a,b,name in stages]
 assert all(info(f)==(1920,1080,60,b-a) for f,(a,b,name) in zip(fs,stages))
else:
 with ThreadPoolExecutor(max_workers=2) as pool:
  fs=list(pool.map(compose,stages))
def grab(f,k):
 c=cv2.VideoCapture(str(f));c.set(cv2.CAP_PROP_POS_FRAMES,k);ok,im=c.read();c.release();assert ok
 return im
def diff(a,b):return round(np.abs(a.astype(float)-b).mean(),3)
old=next(out.glob('*门面与门框能动张量_静能色标.mp4'))
print('boundary RGB mean absolute differences:',diff(grab(old,458),grab(fs[0],0)),diff(grab(fs[0],277),grab(fs[1],0)))
assert diff(grab(old,458),grab(fs[0],0))<2.5 and diff(grab(fs[0],277),grab(fs[1],0))<2.5
clip=fs[1]
c=cv2.VideoCapture(str(clip));prev=None;scores=[]
while True:
 ok,img=c.read()
 if not ok:break
 img=cv2.resize(img,(320,180),interpolation=cv2.INTER_AREA)
 if prev is not None:scores.append(diff(prev,img))
 prev=img
c.release();assert len(scores)==554
print('last 60 frame transitions mean/min/max:',np.mean(scores[-60:]),min(scores[-60:]),max(scores[-60:]), 'peak overall',max(scores))
assert min(scores[-60:])>.08 and all(v-max(l,h)<2.0 for l,v,h in zip(scores,scores[1:],scores[2:]))
tail=grab(clip,554);assert tail.mean()>40
cv2.imwrite(str(r/'delivered-frame.jpg'),cv2.resize(tail,(960,540),interpolation=cv2.INTER_AREA))
for f in fs:
 assert not (out/f.name).exists()
for f in fs:f.rename(out/f.name)
