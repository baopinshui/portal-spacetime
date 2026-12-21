from pathlib import Path
import subprocess as sp,imageio_ffmpeg as iff,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
r=Path('tmp/chapter-two');out=Path('剪辑/视频');master=r/'master.mp4'
old=next(out.glob('*网格持续内流_红叉左移.mp4'))
sections=[(15872,16215,'第一节_网格退场与绕向桌前'),(16215,16512,'第二节_从二维到三维_章节标题'),(16512,16901,'第二节_回到桌面曲面')]
def fmt(f):
 c=cv2.VideoCapture(str(f));v=tuple(round(c.get(i)) for i in (3,4,5,7));c.release();return v
assert fmt(master)==(1920,1080,60,1029)
def export(sec):
 a,b,n=sec;dest=r/(n+'.mp4');src=['-i',str(master)]
 v=f'[0:v]trim=start_frame={a-15872}:end_frame={b-15872},setpts=PTS-STARTPTS'
 if a==15872:
  src+=['-i',str(old)]
  # Carry the exact graded frames at the edit into the new render for 0.3 s.
  graph=("[0:v]split[head][rest];[head]trim=end_frame=18,settb=1/60,setpts=N[new];"
         "[1:v]trim=start_frame=212:end_frame=230,settb=1/60,setpts=N[old];"
         "[old][new]blend=all_expr='A*(1-N/18)+B*N/18'[intro];"
         "[rest]trim=start_frame=18:end_frame=343,settb=1/60,setpts=N[body];"
         "[intro][body]concat=n=2:v=1:a=0,settb=1/60,setpts=N[v]")
 else:graph=v+'[v]'
 sp.run([iff.get_ffmpeg_exe(),'-loglevel','error','-y',*src,'-filter_complex',graph,'-map','[v]','-an','-frames:v',str(b-a),'-c:v','libx264','-preset','fast','-threads','5','-crf','15','-color_range','tv','-color_trc','bt709','-colorspace','bt709','-color_primaries','bt709','-movflags','+faststart',str(dest)],check=True)
 assert fmt(dest)==(1920,1080,60,b-a)
 return dest
files=[r/(sec[2]+'.mp4') for sec in sections]
def grab(f,k):
 c=cv2.VideoCapture(str(f));c.set(1,k);ok,img=c.read();c.release();assert ok;return img
def delta(a,b):
 return round(np.abs(cv2.resize(a,(320,180),interpolation=cv2.INTER_AREA).astype(float)-cv2.resize(b,(320,180),interpolation=cv2.INTER_AREA)).mean(),3)
for a,last,b in zip([old,*files[:-1]],[211,342,296],files):
 d=delta(grab(a,last),grab(b,0));print('join',b.stem,d);assert d<5
for t in [16265,16290,16377,16432,16512,16701]:
 k=1 if t<16512 else 2
 img=grab(files[k],t-sections[k][0]);cv2.imwrite(str(r/f'pr-source-{t}.jpg'),cv2.resize(img,(960,540),interpolation=cv2.INTER_AREA))
assert all(not (out/f.name).exists() for f in files)
for f in files:f.rename(out/f.name)

