import pathlib,subprocess as sp,os,json
from pathlib import Path
d=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
f=d/'whip-frames';data=json.loads((f/'frames.json').read_text('utf8'))
assert data['fps']==60 and len(data['frames'])==858
for i,row in enumerate(data['frames']):
 assert row['k']==i and row['width']==1280 and row['height']==720 and abs(row['time']-(i/60))<1e-9
print([ (i,row['chair']['phase'],row['chair']['scale']) for i,row in enumerate(data['frames']) if not i or data['frames'][i-1]['chair']['phase']!=row['chair']['phase']])
assert data['frames'][-1]['chair']['phase']=='rest'
assert data['frames'][-1]['tool']['lift']==0
target=d/'Weyl房间_甩头带动椅子_右甩至滑停.mp4'
sp.run([ff,'-v','error','-y','-framerate','60','-i',f/'%06d.png','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p','-c:v','libx264','-crf','13','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',target],check=True)
sp.run([ff.with_name('ffprobe.exe'),'-v','error','-show_entries','stream=width,height,nb_frames,avg_frame_rate,duration,color_space','-of','json',target],check=True)
from PIL import Image
import numpy as np
atlas=Image.new('RGB',(1296,972))
prev=None;diff=[]
for i in range(858):
 im=Image.open(f/f'{i:06d}.png').convert('RGB')
 ix=[143,148,152,155,158,161,164,168,174,205,300,857]
 if i in ix:
    j=ix.index(i)
    atlas.paste(im.resize((432,243),Image.Resampling.LANCZOS),((j%3)*432,(j//3)*243))
 ar=np.asarray(im.resize((320,180)),dtype=float)
 if prev is not None:diff.append(np.abs(ar-prev).mean())
 prev=ar
atlas.save(d/'whip-review.jpg',quality=94)
print('frame diffs',min(diff),max(diff))