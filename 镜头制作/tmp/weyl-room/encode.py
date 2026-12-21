import pathlib,subprocess as sp,os,json
from pathlib import Path
d=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
f=d/'move';data=json.loads((f/'frames.json').read_text('utf8'))
assert data['fps']==60 and len(data['frames'])==150
for i,row in enumerate(data['frames']):
 assert row['k']==i and row['width']==1920 and row['height']==1080 and abs(row['time']-(15.6+i/60))<1e-9
target=d/'Weyl房间_墙钟至书桌_试镜.mp4'
sp.run([ff,'-v','error','-y','-framerate','60','-i',f/'%06d.png','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p','-c:v','libx264','-crf','13','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',target],check=True)
sp.run([ff.with_name('ffprobe.exe'),'-v','error','-show_entries','stream=width,height,nb_frames,avg_frame_rate,duration,color_space','-of','json',target],check=True)
from PIL import Image
import numpy as np
atlas=Image.new('RGB',(1296,486))
prev=None;diff=[]
for i in range(150):
 im=Image.open(f/f'{i:06d}.png').convert('RGB')
 if i in [0,29,59,89,119,149]:
    j=(i+1)//30
    atlas.paste(im.resize((432,243),Image.Resampling.LANCZOS),((j%3)*432,(j//3)*243))
 ar=np.asarray(im.resize((320,180)),dtype=float)
 if prev is not None:diff.append(np.abs(ar-prev).mean())
 prev=ar
atlas.save(d/'review.jpg',quality=94)
print('frame diffs',min(diff),max(diff))