from pathlib import Path
import json,os,subprocess as sp
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from scene import w,total,base,depart,slide,scale,cases,time_at,prev
from graphics import ff
src=w/'premiere-review.mp4'
pub=w.parents[1]/'视频输出/零厚翻转门_低速软硬材料过门对照.mp4'
def meta(p):
    info=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-count_frames','-show_streams','-of','json',p]))['streams']
    v=next(s for s in info if s['codec_type']=='video')
    assert (int(v['nb_read_frames']),v['avg_frame_rate'],v['width'],v['height'])==(total,'60/1',1920,1080),v
    return [s['codec_type'] for s in info]
def frame(p,k):
    cap=cv2.VideoCapture(str(p));cap.set(cv2.CAP_PROP_POS_FRAMES,k);ok,a=cap.read();cap.release();assert ok,(p,k);return a[:,:,::-1]
def tc(k):
    n=base+k;return f'{n//216000:02}:{n//3600%60:02}:{n//60%60:02}:{n%60:02}'
def diff(a,b):return np.abs(a.astype(float)-b).mean()
print('streams',meta(src),flush=True)
# Verify the signed outer node crossing, not a 2-D bounding box in the exported picture.
for c,(n,exit_t) in cases.items():
    d=w/c
    for k in (depart-1,depart,depart+300):
        with (d/f'body-{k:04}.bin').open('rb') as f: bounds=np.fromfile(f,'f4',8).reshape(2,4)
        maximum=float(bounds[1,2]);assert (maximum>0)==(k<depart),(c,k,maximum)
    assert abs(time_at(depart,c)-exit_t)<1e-8 and abs(time_at(total-1,c)-exit_t-5)<1e-8
    print('exit and end',c,time_at(depart,c),time_at(total-1,c),flush=True)
first=frame(src,0);lastprev=frame(prev/'premiere-review.mp4',1666)
assert diff(first[:900],lastprev[:900])<12
# This patch is inside one unloaded flat face and spans several old checker cells.
patch=frame(src,300)[480:550,928:985,2]
lo,hi=np.percentile(patch,[5,95])
assert lo>65 and hi-lo<8,('unloaded stress face',lo,hi)
print('unloaded stress face blue range',lo,hi,flush=True)
# Check the two independent footage tracks against the final Premiere image, avoiding the HUD and captions.
for k in (610,916,1049,1320):
    im=frame(src,k)
    a=frame(w/'soft.mp4',k-slide);b=frame(w/'hard.mp4',k)[:,480:1440]
    for plain,half in ((a,im[:,:960]),(b,im[:,960:])):
        roi=np.s_[570:900,260:880,:];assert diff(plain[roi],half[roi])<9,(k,diff(plain[roi],half[roi]))
keys=[(0,'接续碎块'),(283,'回到算例初态'),(363,'左侧推入软材料'),(692,'两侧跟拍'),(965,'门面扫过方块'),(1349,'完全出门后五秒')]
sheet=Image.new('RGB',(1500,622),(26,28,32));d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for j,(k,title) in enumerate(keys):
    a=frame(src,k);mag=(a[:,:,0]>235)&(a[:,:,2]>235)&(a[:,:,1]<20);assert mag.mean()<.001
    p=(j%3*500,j//3*311);sheet.paste(Image.fromarray(a).resize((500,281),Image.Resampling.LANCZOS),p);d.text((p[0]+10,p[1]+283),tc(k)+'　'+title,font=font,fill='white')
sheet.save(w/'Premiere实帧.jpg',quality=95)
tmp=w/'export.mp4'
sp.run([ff,'-v','error','-y','-i',src,'-map','0:v','-map','0:a?','-c:v','libx264','-crf','14','-preset','fast','-threads','6','-c:a','copy','-movflags','+faststart',tmp],check=True)
meta(tmp);os.replace(tmp,pub);print(pub,flush=True)
