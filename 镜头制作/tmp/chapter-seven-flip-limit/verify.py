from pathlib import Path
import subprocess as sp,sys,json,os
from PIL import Image,ImageDraw,ImageFont
import numpy as np,cv2
from film import w,base,total,old
from graphics import ff
probe=ff.with_name('ffprobe.exe')
src=w/'premiere-review.mp4'; pub=w.parents[1]/'视频输出/偏心翻转门_曲率推导与零厚穿越.mp4'
def meta(p):
    info=json.loads(sp.check_output([probe,'-v','error','-show_streams','-of','json',p]))['streams']
    v=next(s for s in info if s['codec_type']=='video')
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1920,1080,'60/1',total),v
    return [(s['codec_type'],s['codec_name']) for s in info]
def frame(p,k):
    cap=cv2.VideoCapture(str(p));cap.set(cv2.CAP_PROP_POS_FRAMES,k);ok,f=cap.read();cap.release();assert ok,(p,k)
    return f[:,:,::-1]
def tc(k):
    k=base+k
    return f'{k//216000:02}:{k//3600%60:02}:{k//60%60:02}:{k%60:02}'
print('Premiere streams',meta(src))
keys=[(34,'中屏展开'),(197,'翻转门面压强'),(329,'法向导数与门厚'),(452,'门框与门面'),(524,'薄层峰值增长'),(748,'跟随示踪方块'),(835,'穿越瞬间'),(1070,'通过时间与曲率积分'),(1201,'偏心翻转')]
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
sheet=Image.new('RGB',(1500,3*311),(24,26,29));d=ImageDraw.Draw(sheet)
for j,(k,label) in enumerate(keys):
    im=frame(src,k);mag=(im[:,:,0]>230)&(im[:,:,1]<25)&(im[:,:,2]>230);assert mag.mean()<.001,(k,mag.mean())
    x=j%3*500;y=j//3*311;sheet.paste(Image.fromarray(im).resize((500,281),Image.Resampling.LANCZOS),(x,y));d.text((x+9,y+283),tc(k)+'  '+label,font=font,fill=(244,241,234))
sheet.save(w/'Premiere实帧.jpg',quality=94)
before=w.parents[1]/'视频输出/滚转门三种介质_A门出射三屏.mp4'
first=frame(src,0)[:900];last=frame(before,466)[:900];seam=np.abs(first.astype(float)-last).mean(axis=(0,1))
assert max(seam)<8,seam
# Check that Premiere actually picked up the new motion, dark field and centered typography.
mid=frame(src,200);new=frame(w/'scene.mp4',200);old_mid=frame(old/'premiere-review.mp4',200)
assert np.mean(np.abs(mid[320:680,570:1350].astype(float)-old_mid[320:680,570:1350]))>12
assert np.median(mid[640:910,530:1300])<np.median(new[640:910,530:1300])*0.58
out=w/'review-final.mp4'
sp.run([ff,'-v','error','-y','-i',src,'-map','0:v','-map','0:a?','-c:v','libx264','-crf','15','-preset','fast','-threads','6','-c:a','copy','-movflags','+faststart',out],check=True)
print(meta(out),'seam',seam,flush=True);os.replace(out,pub)
print(pub,total,flush=True)
