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
first=135268
cuts=[0,369,556,899,1255,1494,1811,2088]
names=['时钟方块与不等大双门','时钟方块从A门穿至B门','小方块变焦与双倍钟速','相机弧线穿门与外界线度','外界大时钟变焦与半速走时','静止观者与外界红移','同向过门的方块恢复正常']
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
 t=(k-seq.K0)/60.
 # Two outside epochs surround the same centre event. The centre's ruler follows the Weyl profile.
 z=seq.distance(t if t<0 else 2*t)
 cubeScale=2**(-seq.ss(seq.ramp(-z,-seq.a,seq.a)))
 own=seq.unit(k)
 return (own,cubeScale/own,own/cubeScale)
@lru_cache(maxsize=120)
def layer(own,rel,rate,color1,color2,alpha):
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
 return im.tobytes()
def upper(k):
 t=hot(k,1047,1052)
 t2=t if k>=1047 else hot(k,468,472)
 return layer(*['%.3f'%x for x in vals(k)],t,t2,seq.ease(k,36,80))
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
def publish():
 allpairs=[(staged(i,u),target(i,u)) for i in range(7) for u in [False,True]]
 size=sum(p.stat().st_size for p,t in allpairs)
 print('required',size,'available',shutil.disk_usage(media).free)
 assert all(not t.exists() for p,t in allpairs)
 assert size+30000000<shutil.disk_usage(media).free
 def sha(p):
  h=hashlib.sha256()
  with p.open('rb') as f:
   for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
  return h.hexdigest()
 for s,t in allpairs:
  shutil.copy2(s,t)
  assert sha(s)==sha(t)
 Path('plan.json').write_text(json.dumps(plan(),ensure_ascii=False),'utf8')
if __name__=='__main__':
 for cmd in sys.argv[1:]:
  if cmd in ['upper','scene']:
   for i in range(7):encode(i,cmd=='upper')
  elif cmd=='publish':publish()
  elif cmd=='check':
   for k in [0,465,468,470,472,475,1046,1048,1050,1052,1054,2087]:print(k,vals(k),len(upper(k)))
   print(scratch)

