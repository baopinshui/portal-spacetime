from pathlib import Path
import os,subprocess
from PIL import Image
import numpy as np
d=Path('tmp/time-machine-smooth-overhead');prev=Path('tmp/time-machine-pass/delivery');repeat=Path('tmp/time-machine-second-pass/delivery');fix=d/'delivery'
def pixels(p):return np.asarray(Image.open(p).resize((480,270)),dtype='float32')
old=Path('tmp/time-machine-right-arc/delivery')
for a,b in [(prev/'f1957.jpg',fix/'f0000.jpg'),(fix/'f0370.jpg',old/'f0371.jpg')]:
 diff=np.abs(pixels(a)-pixels(b)).mean();print('join',a.name,b.name,diff);assert diff<1
for j,n,title in [(0,2207,'第四节_时间机器_平滑过顶绕行'),(1,438,'第四节_时间机器_平滑归位再穿门')]:
 folder=d/('part'+str(j));folder.mkdir(exist_ok=True)
 for i in range(n):
  orig=(prev/f'f{i:04}.jpg' if i<1957 else fix/f'f{i-1957:04}.jpg') if not j else (fix/f'f{i+250:04}.jpg')
  if orig.parent==fix and not orig.exists():
   assert int(orig.stem[1:])>=371
   orig=old/orig.name
  dest=folder/f'f{i:04}.jpg'
  if not dest.exists():os.link(orig,dest)
 out=Path('剪辑/视频')/(title+'.mp4')
 av=Path('D:/Flowframes/FlowframesData/pkgs/av')
 subprocess.run([str(av/'ffmpeg.exe'),'-v','error','-n','-framerate','60','-i',str(folder/'f%04d.jpg'),'-frames:v',str(n),'-an','-vf','scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=pc:out_range=tv','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(out)],check=True)
 import json
 stream,=json.loads(subprocess.check_output([str(av/'ffprobe.exe'),'-v','error','-show_entries','stream=nb_frames,width,height,r_frame_rate','-of','json',str(out)]))['streams']
 assert (int(stream['nb_frames']),stream['width'],stream['height'],stream['r_frame_rate'])==(n,1920,1080,'60/1')
