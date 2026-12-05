from pathlib import Path
import json,os,subprocess
from PIL import Image,ImageDraw
stage=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
clip=stage/'final.mp4'
def probe(args):
 return json.loads(subprocess.check_output([str(ff.with_name('ffprobe.exe')),'-v','error',*args,'-of','json',str(clip)]))
stream=probe(['-show_streams'])['streams'][0]
assert (stream['codec_name'],stream['width'],stream['height'],stream['r_frame_rate'],int(stream['nb_frames']),float(stream['duration']))==('h264',1920,1080,'60/1',240,4.)
pts=[float(p['best_effort_timestamp_time']) for p in probe(['-show_frames','-show_entries','frame=best_effort_timestamp_time'])['frames']]
assert len(pts)==240 and max(abs(t-i/60) for i,t in enumerate(pts))<=.000001
frames=[0,30,52,84,120,164,193,220,239]
select='+'.join(f'eq(n,{n})' for n in frames)
data=subprocess.check_output([str(ff),'-v','error','-xerror','-i',str(clip),'-vf',f"select='{select}',scale=320:180",'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'])
n=320*180*3
assert len(data)==len(frames)*n
sheet=Image.new('RGB',(960,594));draw=ImageDraw.Draw(sheet)
for i,frame in enumerate(frames):
 im=Image.frombytes('RGB',(320,180),data[n*i:n*(i+1)])
 x=320*(i%3);y=198*(i//3);sheet.paste(im,(x,y));draw.text((x+4,y+181),f'{frame/60:.2f} s',fill='white')
sheet.save(stage/'sheet.jpg',quality=93)
print('verified',len(pts),stream['duration'],'seconds',stream['r_frame_rate'],clip.stat().st_size,flush=True)
