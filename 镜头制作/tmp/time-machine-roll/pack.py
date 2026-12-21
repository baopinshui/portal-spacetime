from pathlib import Path
import os,subprocess
from PIL import Image
import numpy as np
d=Path('tmp/time-machine-roll');prev=Path('tmp/time-machine-pass/delivery');repeat=Path('tmp/time-machine-second-pass/delivery');fix=d/'delivery'
def pixels(p):return np.asarray(Image.open(p).resize((480,270)),dtype='float32')
for p,q in [(prev/'f1982.jpg',fix/'f0000.jpg'),(fix/'f0385.jpg',repeat/'f0161.jpg')]:
 diff=np.abs(pixels(p)-pixels(q)).mean();print('join',p.name,q.name,diff);assert diff<1
for j,n,title in [(0,2207,'第四节_时间机器_擦身顺势右滚'),(1,438,'第四节_时间机器_右滚归位再次穿门')]:
 folder=d/('part'+str(j));folder.mkdir(exist_ok=True)
 for i in range(n):
  orig=(prev/f'f{i:04}.jpg' if i<1982 else fix/f'f{i-1982:04}.jpg') if not j else (fix/f'f{i+225:04}.jpg' if i<161 else repeat/f'f{i:04}.jpg')
  dest=folder/f'f{i:04}.jpg'
  if not dest.exists():os.link(orig,dest)
 out=Path('剪辑/视频')/(title+'.mp4')
 av=Path('D:/Flowframes/FlowframesData/pkgs/av')
 subprocess.run([str(av/'ffmpeg.exe'),'-v','error','-n','-framerate','60','-i',str(folder/'f%04d.jpg'),'-frames:v',str(n),'-an','-vf','scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=pc:out_range=tv','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(out)],check=True)
 import json
 stream,=json.loads(subprocess.check_output([str(av/'ffprobe.exe'),'-v','error','-show_entries','stream=nb_frames,width,height,r_frame_rate','-of','json',str(out)]))['streams']
 assert (int(stream['nb_frames']),stream['width'],stream['height'],stream['r_frame_rate'])==(n,1920,1080,'60/1')
