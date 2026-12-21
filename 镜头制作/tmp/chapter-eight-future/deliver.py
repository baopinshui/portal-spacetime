from pathlib import Path
import json,os,subprocess as sp,sys,shutil,time,hashlib
import numpy as np
from PIL import Image
import cv2 as cv
import camera as seq
from functools import lru_cache
here=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
probe=ff.with_name('ffprobe.exe')
media=here.parents[1]/'剪辑/视频'
scratch=here/'frames'
source=scratch/'master'
final=scratch/'encode'
final.mkdir(exist_ok=True)
first=seq.first
cuts=[0,580,762,1079,seq.N]
names=['双门中点逆时针环绕一周_减速转向','从B穿出的小门_变焦特写','尺度和乐_跟门回转','看向A_红移包裹的黑区']
prev=json.loads(Path('../chapter-eight-midpoint/plan.json').read_text('utf8'))[-1]
def target(i,upper=False):
 if i==0 and upper:return Path(prev[3])
 f='第八节_'+names[i]+('_场景参数.mov' if upper else '.mp4')
 return (media/'逐帧无损' if upper else media)/f
def staged(i,upper=False):
 return target(i,upper) if i==0 and upper else final/target(i,upper).name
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
sys.path.insert(0,str(here.parent/'film-parameter-overlay'))
from make import line_image,orange

def pic(k):
 return (source if k>=469 else here.parent/'chapter-eight-midpoint/frames/black')/('%04d.png'%k)

@lru_cache(None)
def previous_mask():
 raw=sp.check_output(ffargs()+['-threads','1','-i',prev[3],'-frames:v','1','-pix_fmt','rgba','-f','rawvideo','-'])
 return Image.frombytes('RGBA',(1920,1080),raw).crop((0,0,384,600))
@lru_cache(None)
def layer(alpha,w):
 im=previous_mask().copy()
 if alpha>0:
  col=tuple(round(v+(255-v)*w/255.) for v in orange)
  for j,text in enumerate(['穿出的小门：R=0.5 m','轴向速度≈0.996 m/s']):
   img=line_image(text,col).copy()
   img.putalpha(img.getchannel('A').point(lambda v:round(v*alpha/255)))
   im.alpha_composite(img,(13,445+32*j))
 return im.tobytes()
def upper(k):
 t=k-580
 a=seq.span(t,3,20)*(1-seq.span(t,324,346))
 return layer(round(255*a),round(255*seq.span(t,20,49)) if a else 0)
def encode(i,up):
 out=staged(i,up)
 if out.exists():verify(i,up,out);return
 a,b=cuts[i:i+2];n=b-a
 tmp=out.with_name('writing%d'%i+out.suffix)
 if up:
  args=ffargs()+['-f','rawvideo','-s','384x600','-pix_fmt','rgba','-framerate','60','-i','pipe:0','-vf','format=argb,pad=1920:1080:0:0:color=black@0,setsar=1','-frames:v',str(n),'-an','-c:v','qtrle','-g','1','-threads','1','-pix_fmt','argb','-video_track_timescale','60000','-movflags','+faststart',tmp]
 else:
  args=ffargs()+['-f','image2pipe','-framerate','60','-vcodec','png','-threads','3','-i','pipe:0']+x264(n)+[tmp]
 with sp.Popen(args,stdin=sp.PIPE) as enc:
  for k in range(a,b):
   if up:enc.stdin.write(upper(k));continue
   f=pic(k);start=time.monotonic()
   while not f.exists():
    if 'master error' in Path('render.log').read_text('utf8') or time.monotonic()-start>150:raise RuntimeError(str(f))
    time.sleep(.2)
   enc.stdin.write(f.read_bytes())
  enc.stdin.close();assert enc.wait()==0
 verify(i,up,tmp)
 tmp.rename(out)
if __name__=='__main__':
 for u in [True,False]:
  for i in range(4):encode(i,u)
