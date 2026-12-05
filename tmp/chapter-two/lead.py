from pathlib import Path
import numpy as np,subprocess as sp,imageio_ffmpeg as iff
r=Path('tmp/chapter-two');ff=iff.get_ffmpeg_exe();target=next(r.glob('第一节*.mp4'))
old=next(Path('剪辑/视频').glob('*网格持续内流_红叉左移.mp4'))
def decoder(p,a,b):
 return sp.Popen([ff,'-loglevel','error','-i',str(p),'-vf',f'trim=start_frame={a}:end_frame={b}','-fps_mode','passthrough','-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709','-pix_fmt','yuv420p','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
m=decoder(r/'master.mp4',0,343);o=decoder(old,212,230)
enc=sp.Popen([ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s','1920x1080','-r','60','-colorspace','bt709','-color_range','tv','-color_primaries','bt709','-color_trc','bt709','-i','pipe:0','-an','-c:v','libx264','-threads','6','-preset','veryfast','-crf','15','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(target)],stdin=sp.PIPE)
size=1920*1080*3//2
for i in range(343):
 v=m.stdout.read(size);assert len(v)==size
 if i<18:
  prev=o.stdout.read(size);assert len(prev)==size
  u=i/18
  v=np.rint(np.frombuffer(prev,np.uint8)*(1-u)+np.frombuffer(v,np.uint8)*u).astype(np.uint8).tobytes()
 enc.stdin.write(v)
enc.stdin.close();assert enc.wait()==0 and m.wait()==0 and o.wait()==0

