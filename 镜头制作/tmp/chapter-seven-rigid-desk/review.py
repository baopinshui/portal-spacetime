from assemble import w,root,ff,probe,sp,json,os
from PIL import Image,ImageDraw
from io import BytesIO
import numpy as np

source=w/'sequence-review.mp4'
def frames(p):
    streams=json.loads(sp.check_output([probe,'-v','error','-select_streams','v:0','-count_frames','-show_streams','-of','json',p]))['streams']
    s=streams[0]
    assert (s['width'],s['height'],s['avg_frame_rate'],int(s['nb_read_frames']))==(1920,1080,'60/1',915)

def still(k):
    return Image.open(BytesIO(sp.check_output([ff,'-v','error','-ss',f'{k/60:.8f}','-i',source,'-frames:v','1','-c:v','png','-f','image2pipe','-']))).convert('RGB')

frames(source)
prev=Image.open(w.parent/'chapter-seven-corner'/'PR-116055.png').convert('RGB')
curr=still(0);delta=np.abs(np.array(prev,dtype=float)[:850]-np.array(curr,dtype=float)[:850]).mean()
print('join delta',delta,flush=True)
sheet=Image.new('RGB',(1440,3*290),(25,25,26));draw=ImageDraw.Draw(sheet)
for j,k in enumerate([0,21,148,254,418,547,611,762,894]):
    im=still(k)
    if k==148:im.save(w/'第一镜_PR实帧.jpg',quality=94)
    x=j%3*480;y=j//3*290;sheet.paste(im.resize((480,270),Image.Resampling.LANCZOS),(x,y))
    f=116056+k;draw.text((x+8,y+272),f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}',fill='white')
sheet.save(w/'书桌四镜_PR实帧.jpg',quality=92)
stage=w/'review-share.mp4'
sp.run([ff,'-v','error','-y','-i',source,'-map','0:v','-map','0:a?','-c:v','libx264','-crf','16','-preset','fast','-threads','6','-c:a','copy','-movflags','+faststart',stage],check=True)
frames(stage)
target=root/'视频输出/书桌四镜_剪切形变与出射角速度.mp4'
if not target.exists():os.link(stage,target)
assert os.path.samefile(stage,target)
