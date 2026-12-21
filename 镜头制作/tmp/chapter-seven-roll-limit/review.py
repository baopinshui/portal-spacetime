from pathlib import Path
import os,subprocess as sp,sys,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from prepare import w,total,base
sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
from make import ff

src=w/'premiere-review.mp4'
out=w.parents[1]/'视频输出/滚转门_门面曲率与零厚穿越.mp4'
stage=w/'review-final.mp4'
def check(path):
    v=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-count_frames','-show_streams','-of','json',path]))['streams'][0]
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'60/1',total),v
def image(path,k):
    data=sp.check_output([ff,'-v','error','-ss',str(k/60),'-i',path,'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    return np.frombuffer(data,np.uint8).reshape(1080,1920,3)
check(src)
sp.run([ff,'-v','error','-y','-i',src,'-map','0:v:0','-map','0:a?','-c:v','libx264','-crf','15','-preset','fast','-threads','6','-c:a','copy','-movflags','+faststart',stage],check=True)
check(stage)
prior=w.parents[1]/'视频输出/滚转门三种介质_A门出射三屏.mp4'
a,b=image(prior,466)[:900],image(stage,0)[:900]
seam=np.abs(a.astype(float)-b).mean(axis=(0,1))
print('Previous cut (RGB mean absolute delta)',seam,flush=True)
assert seam.max()<8
sheet=Image.new('RGB',(1500,3*308),(24,26,30))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
draw=ImageDraw.Draw(sheet)
for i,(k,label) in enumerate([(23,'中屏向两侧展开'),(201,'门面与门框'),(304,'门面能量密度'),(510,'厚度与发散阶'),(574,'薄层极限'),(738,'相机跟随示踪方块'),(854,'方块穿过零厚门'),(898,'相机通过'),(1156,'固有时与曲率积分')]):
    im=image(stage,k)
    # Magenta is the solver's explicit failure color; find filled error patches.
    bad=(im[:,:,0]>235)&(im[:,:,1]<20)&(im[:,:,2]>235)
    assert bad.mean()<.001,(k,bad.mean())
    x=i%3*500;y=i//3*308
    sheet.paste(Image.fromarray(im).resize((500,281),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+9,y+284),label,font=font,fill=(238,239,241))
sheet.save(w/'Premiere实帧.jpg',quality=94)
os.replace(stage,out)
print('Published',out,total,flush=True)
