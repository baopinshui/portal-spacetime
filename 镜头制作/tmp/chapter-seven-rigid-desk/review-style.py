from io import BytesIO
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from assemble import w,root,ff,probe,sp,json,os,edge

export=w/'sequence-style-review.mp4'
def frame(p,k):
    data=sp.check_output([ff,'-v','error','-ss',f'{k/60:.9f}','-i',p,'-frames:v','1','-c:v','png','-f','image2pipe','-'])
    return Image.open(BytesIO(data)).convert('RGB')

def check(p):
    s=json.loads(sp.check_output([probe,'-v','error','-count_frames','-select_streams','v:0','-show_streams','-of','json',p]))['streams'][0]
    assert (s['width'],s['height'],s['avg_frame_rate'],int(s['nb_read_frames']))==(1920,1080,'60/1',975)

check(export)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
sheet=Image.new('RGB',(1440,900),(28,29,30));ink=ImageDraw.Draw(sheet)
for j,(k,caption) in enumerate([(-20,'书桌进场前'),(12,'旧画面和参数同步左移'),(24,'旋转持续到滑出'),(148,'顶面受剪力'),(262,'两个方块同时过门'),(418,'快慢过门计时'),(543,'方门与圆盘'),(611,'弯曲轨迹'),(890,'出口俯视')]):
    im=frame(export,60+k);x=j%3*480;y=j//3*300
    sheet.paste(im.resize((480,270),Image.Resampling.LANCZOS),(x,y))
    ink.text((x+10,y+273),caption,'white',font)
sheet.save(w/'直边棋盘块_PR实帧.jpg',quality=94)
# Compare the same stationary viewport coordinates after undoing the panel's push.
# Moving object silhouettes distinguish continuing simulation from a sliding still.
live=w/'旋转衔接全长.mp4'
sample=[2,8,14,20]
for prev,now in zip(sample,sample[1:]):
    left_now=edge(now)
    left_prev=edge(prev)
    a=np.array(frame(export,60+prev))[:890,left_prev-left_now:left_prev]
    b=np.array(frame(export,60+now))[:890,:left_now]
    d=float(np.abs(a.astype(float)-b.astype(float)).mean())
    print('push-compensated mean difference',prev,now,d,flush=True)
    assert d>1.

target=root/'视频输出/书桌四镜_剪切形变与出射角速度.mp4'
temp=target.with_name('书桌四镜_预览更新中.mp4')
sp.run([ff,'-v','error','-y','-i',export,'-map','0:v','-map','0:a?','-c:v','libx264','-crf','16','-preset','fast','-threads','6','-c:a','copy','-movflags','+faststart',temp],check=True)
check(temp)
os.replace(temp,target)
