from pathlib import Path
import json,os,subprocess as sp,sys,shutil,time,hashlib
from functools import lru_cache
import numpy as np
from PIL import Image
import cv2 as cv
import path as seq
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'film-parameter-overlay'))
from make import line_image,ff,orange
probe=ff.with_name('ffprobe.exe')
media=here.parents[1]/'剪辑/视频'
scratch=Path(Path('scratch.txt').read_text())
source=scratch/'master'
final=scratch/'encode'
final.mkdir(exist_ok=True)
first=137356
cuts=[0,200]
names=['方块渐隐与原路退出_双门相对']
def target(i,upper=False):
 f='第八节_'+names[i]+('_场景参数.mov' if upper else '.mp4')
 return (media/'逐帧无损' if upper else media)/f
def staged(i,upper=False):
 return final/target(i,upper).name
def safe(f):
 return str(f).replace('\\','/')
def plan():
 return [[first+cuts[i],first+cuts[i+1],*[safe(target(i,u)) for u in (False,True)]] for i in range(len(names))]
white=(255,255,255)
def hot(k,start,end):
 if k<start:return white
 t=seq.ease(k,end+12,end+30)
 return tuple(round(x+(255-x)*t) for x in orange)
def vals(k):
 own=seq.pose(k)[2]
 return own,.5/own,2*own
@lru_cache(maxsize=120)
def layer(own,rel,rate,color1,color2,alpha,k):
 im=Image.new('RGBA',(384,640))
 def add(s,y,ink=white,fade=1.):
  if not fade:return
  art=line_image(s,ink)
  if fade<1:
   art=art.copy();art.putalpha(art.getchannel('A').point(lambda a:round(a*fade)))
  assert art.width+13<im.width and 165+y+art.height<im.height
  im.alpha_composite(art,(13,165+y))
 for j,s in enumerate(('光速：299792458 m/s','相机四速：视作静态观者','频移：开','光路：零测地线')):
  add(s,32*j)
 for j,s in enumerate(('门对：R=2 m','a=0.09 m  h≈0.0573 m','B 门尺度：×0.5（R=1 m）')):
  add(s,136+32*j)
 add('随身尺度：×'+own,240,color1)
 add('外界钟速：×'+own,272,color1,alpha)
 add('方块：理想时钟',312,white,alpha)
 add('相对线度：×'+rel,344,color2,alpha)
 add('相对钟速：×'+rate,376,color2,alpha)
 if seq.gate0<k<199:
  motion=seq.ease(k,seq.gate0,seq.gate0+11)*(1-seq.ease(k,seq.gate1,199))
  t=seq.ramp(k,seq.gate0,seq.gate1)
  rate=30*t*t*(1-t)**2*60/(seq.gate1-seq.gate0)
  add('双门绕各自竖轴转动',280,white,motion)
  for i,angle in enumerate([59,-57]):
   speed=seq.rad(angle)*rate
   value=('%.3f'%abs(speed))
   if speed<0 and value!='0.000':value='−'+value
   add(('A','B')[i]+' 门 ω ≈ '+value+' rad/s',312+32*i,orange,motion)
 return im.tobytes()
def upper(k):
 color=hot(k,35,37)
 return layer(*['%.3f'%x for x in vals(k)],color,color,1-seq.ease(k,22,79),k)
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
def encode(i,u):
 a,b=cuts[i:i+2];n=b-a
 output=staged(i,u);tmp=output.with_name('part'+output.suffix)
 if not output.exists():
  if u:
   args=ffargs()+['-f','rawvideo','-pix_fmt','rgba','-s','384x640','-framerate','60','-i','pipe:0','-an','-vf','format=argb,pad=1920:1080:0:0:color=black@0,setsar=1','-c:v','qtrle','-g','1','-pix_fmt','argb','-threads','1','-video_track_timescale','60000','-movflags','+faststart',tmp]
   with sp.Popen(args,stdin=sp.PIPE) as p:
    for k in range(a,b):p.stdin.write(upper(k))
    p.stdin.close()
    assert p.wait()==0
  else:
   t=time.monotonic()
   while not (source/f'{b-1:04d}.png').exists():
    if time.monotonic()-t>650 or 'master error' in Path('render.log').read_text('utf8'):raise RuntimeError('check renderer')
    time.sleep(1)
   assert all((source/f'{k:04d}.png').exists() for k in range(a,b))
   sp.run(ffargs()+['-framerate','60','-threads','4','-start_number',str(a),'-i',str(source/'%04d.png')]+x264(n)+[tmp],check=True)
  verify(i,u,tmp)
  tmp.rename(output)
 else:verify(i,u,output)
