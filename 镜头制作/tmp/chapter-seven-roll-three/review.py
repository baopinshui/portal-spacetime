from io import BytesIO
from compose import w,root,ff,plan,sp,json,total,cases
import numpy as np
from PIL import Image

source=w/'premiere-review.mp4'
def check(path):
    s=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-count_frames','-select_streams','v:0','-show_streams','-of','json',path]))['streams'][0]
    assert (s['width'],s['height'],s['avg_frame_rate'],int(s['nb_read_frames']))==(1920,1080,'60/1',total)

def image(p,k):
    data=sp.check_output([ff,'-v','error','-ss',f'{k/60:.9f}','-i',p,'-frames:v','1','-f','image2pipe','-c:v','png','-'])
    return Image.open(BytesIO(data)).convert('RGB')

check(source)
clear=plan['clear'];assert total-clear==300
first=image(source,0)
prev=image(w.parent/'chapter-seven-rigid-desk/sequence-style-review.mp4',974)
delta=np.abs(np.asarray(first,dtype=float)[:900]-np.asarray(prev,dtype=float)[:900]).mean()
print('desk cut mean RGB difference',round(delta,3),flush=True)
assert delta<7
sheet=Image.new('RGB',(1440,810))
for i,k in enumerate([0,22,70,clear,clear+150,total-1]):
    frame=image(source,k);sheet.paste(frame.resize((480,270),Image.Resampling.LANCZOS),((i%3)*480,(i//3)*270+135))
    if k==clear:frame.save(w/'出门实帧.jpg',quality=95)
sheet.crop((0,135,1440,675)).save(w/'三屏实帧.jpg',quality=94)
for case,info in plan['cases'].items():
    assert abs((info['last']-info['start'])*60-clear)<1e-8
    assert info['firstFrame']>=plan['push']
target=root/'视频输出/滚转门三种介质_A门出射三屏.mp4'
stage=target.with_suffix('.pending.mp4')
sp.run([ff,'-y','-v','error','-i',source,'-map','0:v','-map','0:a?','-c:v','libx264','-crf','16','-preset','fast','-threads','6','-c:a','copy','-movflags','+faststart',stage],check=True)
check(stage)
import os
os.replace(stage,target)
