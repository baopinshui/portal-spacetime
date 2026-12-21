from pathlib import Path
import json,os,subprocess as sp,sys,shutil,time,hashlib
import numpy as np
from PIL import Image
import cv2 as cv
import path as seq
here=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
probe=ff.with_name('ffprobe.exe')
media=here.parents[1]/'剪辑/视频'
scratch=here/'frames'
source=scratch/'black'
final=scratch/'encode'
final.mkdir(exist_ok=True)
first=seq.first
cuts=[0,seq.N]
names=['双门中点逆时针环绕一周']
prev=json.loads(Path('../chapter-eight-backout/plan.json').read_text('utf8'))[-1]
def target(i,upper=False):
 f='第八节_'+names[i]+('_场景参数.mov' if upper else '_束缚态黑区.mp4')
 return (media/'逐帧无损' if upper else media)/f
def staged(i,upper=False):
 return final/target(i,upper).name
def safe(f):
 return str(f).replace('\\','/')
def plan():
 return [[first+cuts[i],first+cuts[i+1],*[safe(target(i,u)) for u in (False,True)]] for i in range(len(names))]
def ffargs():
 return [ff,'-nostdin','-y','-loglevel','error','-xerror']
def x264(n,crf=11):
 return ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
    '-frames:v',str(n),'-an','-c:v','libx264','-crf',str(crf),'-preset','fast','-threads','6','-g','60',
    '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
def verify(i,u,path):
 n=cuts[i+1]-cuts[i]
 a=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_streams','-show_entries','packet=flags,pts_time','-show_packets','-show_entries','packet=flags,pts_time','-count_frames',path]))
 s,=a['streams']
 assert [s[x] for x in ['codec_name','pix_fmt','avg_frame_rate','nb_read_frames','width','height','start_time']]==['qtrle' if u else 'h264','argb' if u else 'yuv420p','60/1',str(n),1920,1080,'0.000000'],s
 assert len(a['packets'])==n
 assert max(abs(t-j/60) for j,t in enumerate(sorted(float(p['pts_time']) for p in a['packets'])))<1e-6
 if u:assert all('K' in p['flags'] for p in a['packets'])
 else:assert s['color_space']==s['color_primaries']==s['color_transfer']=='bt709'
 print('verified',i,'mask' if u else 'scene',n,round(path.stat().st_size/1e6,1),'MB',flush=True)
def encode(u):
 n=seq.N;out=staged(0,u)
 if out.exists():verify(0,u,out);return
 tmp=out.with_name('progress'+out.suffix)
 if u:
  args=ffargs()+['-threads','1','-i',prev[3],'-vf',f'trim=start_frame=199:end_frame=200,setpts=PTS-STARTPTS,loop=loop={n-1}:size=1:start=0,setpts=N/(60*TB),setsar=1','-an','-frames:v',str(n),'-c:v','qtrle','-g','1','-pix_fmt','argb','-threads','1','-video_track_timescale','60000','-movflags','+faststart',tmp]
  sp.run(args,check=True)
 else:
  t0=time.monotonic()
  args=ffargs()+['-f','image2pipe','-framerate','60','-vcodec','png','-threads','3','-i','pipe:0']+x264(n)+[tmp]
  with sp.Popen(args,stdin=sp.PIPE) as p:
   for k in range(n):
    f=source/('%04d.png'%k);start=time.monotonic()
    while not f.is_file():
     if 'black error' in Path('render.log').read_text('utf8') or time.monotonic()-start>120:raise RuntimeError('missing '+str(f))
     time.sleep(.24)
    p.stdin.write(f.read_bytes())
    if k%60==59:print('sent',k+1,'%.2f'%(time.monotonic()-t0),flush=True)
   p.stdin.close();assert p.wait()==0
 verify(0,u,tmp)
 tmp.rename(out)
if __name__=='__main__':
 encode(True);encode(False)
