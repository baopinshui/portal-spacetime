import gzip
import json
import subprocess
import sys
import xml.etree.ElementTree as E

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from manual import w,old,path,motion,cue,first,cuts,delay,names

shared=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions
helper=(shared/'verify.py').read_text('utf8');exec(helper[helper.index('def track_rows'):helper.index('def rgb(')])

project=w.parents[1]/'剪辑/传送门.prproj'
backup=w/'preinstall.prproj'
T=4233600000
before=track_rows(backup);after=track_rows(project)
def row(a,b):return ('传送门','VideoClipTrack','0','ClipItems',a*T,b*T)
for a,b in zip(path.boundaries,path.boundaries[1:]):before.remove(row(a,b))
for a,b in zip(cuts,cuts[1:]):after.remove(row(a,b))
assert before==after and captions(backup)==captions(project)
assert (107826,cue+1,'现在，我们终于可以直面传送门悖论的非惯性版本了！') in captions(project)

poses=json.loads((w/'poses.json').read_text('utf8'))
original=json.loads((motion/'poses.json').read_text('utf8'))
for k in range(351,507):
    for key in ['q','aim','t','fov','ink']:
        assert np.allclose(poses[delay+k][key],original[k][key],rtol=0,atol=1.e-10),(k,key)
for r in range(81,234):
    x=path.prior.phase(path.hand_speed(r));p=poses[426+delay+r]
    eye,at,zoom=path.arrive(x)
    assert np.allclose(eye,p['q']) and np.allclose(at,p['aim']) and np.isclose(zoom,p['fov']) and np.isclose((x-78)/60,p['t'])
half=path.midpoint;f=cue-(path.T0+delay)
assert abs(half-f)<.5
assert np.allclose(poses[cue-first]['q'],original[426+f]['q'])
for k in range(0,237):
    p=poses[660+delay+k];eye,at,t,zoom,ink=path.departure(1.5*k)
    assert np.allclose(eye,p['q']) and np.isclose(t,p['t'])

def img(k):return Image.open(w/'program'/f'pr-{k}.png').convert('RGB')
def reg(im):return np.array(im.crop((0,0,1920,934)).resize((480,234)),float)
err=[];files=list(names)+path.names[3:]
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
    source=project.parent/'视频'/(files[i]+'.mp4')
    v=cv2.VideoCapture(str(source));assert [v.get(n) for n in [7,5,3,4]]==[b-a,60,1920,1080];v.release()
    for p in (w/'program').glob('pr-*.png'):
        k=int(p.stem[3:])
        if a<=k<b:
            cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',f'{(k-a)/60:.9f}','-i',str(source),'-frames:v','1',
                 '-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
            frame=Image.frombytes('RGB',(1920,1080),subprocess.check_output(cmd))
            err.append(np.abs(reg(img(k))-reg(frame)).mean())
assert len(err)==17 and max(err)<4,err
raw=Image.open(motion/'title'/f'f{426+f:04}.png').convert('RGB')
diff=np.abs(reg(img(cue))-reg(raw)).mean()
assert diff<6,diff
out=Image.new('RGB',(1440,304),'#191d22');d=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for i,(k,text) in enumerate([(108038,'原机位开始俯冲'),(cue,'“非惯性版本了！”句末 · 俯冲中点'),(108243,'断面正对镜头')]):
    x=480*i
    out.paste(img(k).resize((480,270),Image.Resampling.LANCZOS),(x,0))
    d.text((x+6,274),f'{k//3600:02}:{k//60%60:02}:{k%60:02}   '+text,font=font,fill='white')
out.save(w/'非惯性版本句末_PR实帧.jpg',quality=95)
print('Cue',cue,'original dive phase',f,'exact midpoint',round(half,3),'native frame mean error',round(diff,3),'program exports',len(err))
