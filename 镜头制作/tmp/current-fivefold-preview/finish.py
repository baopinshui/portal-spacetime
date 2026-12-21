from pathlib import Path
from fractions import Fraction
import os,json,subprocess as sp
w=Path(__file__).resolve().parent
bin=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffprobe.exe')).parent
target=Path('D:/传送门_当前进度_五倍速预览.mp4')
stage=w/'completed.inprogress.mp4'
parts=[w/f'part-{i:02d}.mp4' for i in range(11)]
def probe(f):
 return json.loads(sp.check_output([bin/'ffprobe.exe','-v','error','-show_streams','-show_format','-of','json',f]))['streams']
total=0
for i,file in enumerate(parts):
 z=probe(file)
 assert len(z)==1 and z[0]['r_frame_rate']=='12/1' and (z[0]['width'],z[0]['height'])==(1920,1080)
 count=int(z[0]['nb_frames']);assert abs(count-min(10800,112166-i*10800)/5)<1
 total+=count
listing=w/'parts.ffconcat'
listing.write_text('ffconcat version 1.0\n'+''.join(f"file '{p.name}'\n" for p in parts),'ascii')
sp.run([bin/'ffmpeg.exe','-hide_banner','-loglevel','warning','-y','-f','concat','-i',listing,'-map','0:v:0','-an','-c:v','copy','-bsf:v','h264_metadata=tick_rate=120/1,setts=pts=PTS/5:dts=DTS/5:duration=DURATION/5','-video_track_timescale','60000','-movflags','+faststart',stage],check=True)
z=probe(stage)
assert len(z)==1
v=z[0]
assert v['codec_name']=='h264' and v['r_frame_rate']==v['avg_frame_rate']=='60/1' and abs(total*5-112166)<5 and int(v['nb_frames'])==total
assert abs(Fraction(v['time_base'])*int(v['duration_ts'])-Fraction(total,60))<Fraction(1,60000)
result=sp.check_output([bin/'ffprobe.exe','-v','error','-select_streams','v:0','-show_entries','packet=pts,duration','-of','csv=p=0',stage]).decode().splitlines()
packets=[tuple(map(int,line.split(','))) for line in result]
assert sorted(packets)==[(n*1000,1000) for n in range(total)]
# Decode samples at the beginning, final frame and both sides of all 10 joins.
for n in sorted({0,total-1}|{i*2160+d for i in range(1,11) for d in (-1,0)}):
 cmd=[bin/'ffmpeg.exe','-v','error','-xerror','-ss',f'{n/60:.7f}','-i',stage,'-frames:v','1','-vf','scale=32:18','-f','rawvideo','-pix_fmt','rgb24','-']
 assert len(sp.check_output(cmd))==32*18*3,(n,cmd)
if target.exists():raise FileExistsError(target)
os.rename(stage,target)
print(str(target),target.stat().st_size,total,v['duration'],v['width'],v['height'],flush=True)
for file in parts:file.unlink()
