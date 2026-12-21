from pathlib import Path
import sys,json,os,subprocess as sp
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from shot import w,prev,base,start,next_start,finish
from graphics import ff

src=w/'premiere-review.mp4'
pub=w.parents[1]/'视频输出'
def metadata(p,frames):
    stream=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-count_frames','-show_streams','-of','json',p]))['streams'][0]
    assert (int(stream['nb_read_frames']),stream['avg_frame_rate'],stream['width'],stream['height'])==(frames,'60/1',1920,1080),(p,stream)
def image(path,k):
    c=cv2.VideoCapture(str(path));c.set(cv2.CAP_PROP_POS_FRAMES,k);ok,im=c.read();c.release();assert ok,k
    return im[:,:,::-1]
def timestamp(k):
    n=base+k;return f'{n//216000:02}:{n//3600%60:02}:{n//60%60:02}:{n%60:02}'
def encode(lo,hi,title):
    out=w/(title+'.mp4')
    sp.run([ff,'-v','error','-y','-i',src,'-vf',f'trim=start_frame={lo}:end_frame={hi},setpts=PTS-STARTPTS','-an','-c:v','libx264','-crf','15','-preset','fast','-threads','6','-movflags','+faststart',out],check=True)
    metadata(out,hi-lo);os.replace(out,pub/out.name)
metadata(src,finish)
# Check continuity of the previous shot and the new fragment shot at the Premiere cut.
a,b=image(src,next_start-1),image(src,next_start)
jump=np.abs(a[280:900].astype(float)-b[280:900]).mean()
prevframe=image(src,next_start-2)
nextframe=image(src,next_start+1)
neighbors=[np.abs(prevframe[280:900].astype(float)-a[280:900]).mean(),np.abs(nextframe[280:900].astype(float)-b[280:900]).mean()]
assert jump < max(neighbors)*1.15+0.5,(jump,neighbors)
cur=image(src,1319)
rgb=cur[350:850,660:1290].astype(float)
assert ((rgb[:,:,0]>115)&(rgb[:,:,0]>rgb[:,:,1]*1.8)&(rgb[:,:,0]>rgb[:,:,2]*1.8)).sum()>260
assert ((rgb[:,:,1]>100)&(rgb[:,:,0]<.65*rgb[:,:,1])&(rgb[:,:,2]>90)).sum()>1800
# With the overlay cleared the timeline should reproduce the renderer's fragment cloud.
roi=np.s_[300:875,640:1510,:]
last=image(src,1640);raw=image(w/'scene.mp4',1640-start)
assert np.abs(last[roi].astype(float)-raw[roi]).mean()<12
oldlast=image(prev/'premiere-review.mp4',1200);newlast=image(src,1200)
assert np.abs(oldlast[roi].astype(float)-newlast[roi]).mean()>20
keys=[(837,'穿越瞬间'),(1110,'相机留在出口近处'),(1230,'同一方块接入碎裂镜头'),(1319,'门面上的应力红带'),(1415,'体素开始分开'),(1602,'碎块独立飞散')]
out=Image.new('RGB',(1500,2*311),(25,27,32));d=ImageDraw.Draw(out);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for j,(k,s) in enumerate(keys):
    im=image(src,k);mag=(im[:,:,0]>235)&(im[:,:,2]>235)&(im[:,:,1]<20);assert mag.mean()<.001
    x=j%3*500;y=j//3*311;out.paste(Image.fromarray(im).resize((500,281),Image.Resampling.LANCZOS),(x,y));d.text((x+8,y+283),timestamp(k)+'　'+s,font=font,fill='white')
out.save(w/'Premiere实帧.jpg',quality=94)
encode(765,finish,'零厚翻转门_近景穿越与体素碎裂')
encode(0,next_start,'偏心翻转门_曲率推导与零厚穿越')
print('published',finish-765,next_start,'seam',jump,flush=True)
