from pathlib import Path
import subprocess as sp, sys, json, numpy as np, shutil
from PIL import Image
sys.path.insert(0,'../film-parameter-overlay')
from make import ff
probe=ff.with_name('ffprobe.exe')
media=Path('../../剪辑/视频').resolve()
old='第八节_绿墙出口匀速收弯直出_渐缓回正'
title='第八节_时空构造结论_双门停留'
base=media/(old+'.mp4')
upper=media/'逐帧无损'/(old+'_场景参数.mov')
files=[media/(title+'.mp4'),media/'逐帧无损'/(title+'_场景参数.mov'),media/'第八节_不等大非惯性门完整时空构造.png']
local=[Path('hold.mp4'),Path('hold.mov'),Path('layout.png')]
assert all(not f.exists() for f in files)
def render(*cmd):sp.run([ff,'-nostdin','-y','-v','error','-xerror',*cmd],check=True)
render('-i',base,'-map','0:v:0','-an','-vf','select=eq(n\\,724),tpad=stop_mode=clone:stop=225,setpts=N/(60*TB)','-r','60','-frames:v','226','-c:v','libx264','-preset','fast','-crf','6','-threads','6','-pix_fmt','yuv420p','-g','60','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv','-movflags','+faststart',local[0])
# The parameter overlay is already a lossless all-keyframe qtrle. Keep its packets unchanged.
render('-ss','8.316666667','-i',upper,'-map','0:v:0','-an','-frames:v','226','-c:v','copy','-video_track_timescale','60000','-movflags','+faststart',local[1])
for j,p in enumerate(local[:2]):
 st=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_streams','-count_frames',p]))['streams'][0]
 f=[st[k] for k in ['width','height','avg_frame_rate','nb_read_frames','codec_name','pix_fmt','start_time']]
 print(p,f)
 assert f==[1920,1080,'60/1','226','qtrle' if j else 'h264','argb' if j else 'yuv420p','0.000000']
 if j:
    a=json.loads(sp.check_output([probe,'-v','error','-show_entries','packet=flags','-of','json',p]))['packets']
    assert len(a)==226 and all('K' in x['flags'] for x in a)
 else:assert st['color_space']=='bt709'
def frame(p,k,fmt):
 return np.frombuffer(sp.check_output([ff,'-v','error','-i',p,'-vf',f'select=eq(n\\,{k})','-frames:v','1','-pix_fmt',fmt,'-f','rawvideo','-']),np.uint8)
y=frame(base,724,'yuv420p')
a=frame(upper,724,'argb')
for k in [0,225]:
 delta=abs(y.astype('int16')-frame(local[0],k,'yuv420p'))
 assert delta.mean()<1 and np.array_equal(a,frame(local[1],k,'argb'))
 print('splice mean YUV difference',delta.mean())
art=Image.open(local[2])
assert art.size==(1920,1080) and art.mode=='RGBA'
assert art.getpixel((45,45))==(0,0,0,176)
assert np.all(np.array(art)[150:445,16:313,3]==176)
assert np.all(np.array(art)[969:1050,16:1904,3]==176)
for src,dest in zip(local,files):
 shutil.copyfile(src,dest)
 print(dest)
