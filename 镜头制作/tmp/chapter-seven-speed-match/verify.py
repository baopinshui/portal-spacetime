import gzip
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as E

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from trajectory import w, names, boundaries, early_camera, arrive, hand_speed, departure

shared=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions
helper=(shared/'verify.py').read_text('utf8')
exec(helper[helper.index('def track_rows'):helper.index('def rgb(')])
project=w.parents[1]/'剪辑/传送门.prproj'
assert track_rows(project)==track_rows(w/'preinstall.prproj')
cap=captions(project);assert cap==captions(w/'preinstall.prproj')
assert any(b==107826 and txt.endswith('符合审美的时空。') for a,b,txt in cap)

poses=json.loads((w/'poses.json').read_text())
times=np.array([p['t'] for p in poses])
assert np.all(np.diff(times)>0) and len(times)==897
positions=np.array([arrive(s)[0] for s in np.linspace(-75,105,2001)])
arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(positions,axis=0),axis=1))]
fraction=np.interp(early_camera(0),np.linspace(-75,105,2001),arc)/arc[-1]
assert abs(fraction-.5)<.0001
assert np.allclose(poses[426]['q'],arrive(early_camera(0))[0])
assert np.allclose(np.diff([hand_speed(x) for x in range(88,128)]),.601)
assert np.allclose(np.diff([hand_speed(x) for x in range(135,234)]),205/103)
for i in (661,682,754,816,896):
    assert np.isclose(poses[i]['t'],departure(1.5*(i-660))[2])
for a,b in [(510,557),(557,660),(660,897)]:
    seen=set()
    for i in range(a,b):
        digest=hashlib.sha256((w/'native'/f'f{i:04}.png').read_bytes()).digest()
        assert digest not in seen,(a,b,i)
        seen.add(digest)

def image(k):
    return Image.open(w/'program'/f'pr-{k}.png').convert('RGB')
def region(img):
    return np.array(img.crop((0,0,1920,940)).resize((480,235)),dtype=float)
def tc(k):
    return f'00:{k//3600:02}:{k//60%60:02}:{k%60:02}'

errors=[]
for idx,name in enumerate(names):
    a,b=boundaries[idx:idx+2]
    src=project.parent/'视频'/(name+'.mp4')
    v=cv2.VideoCapture(str(src))
    assert [v.get(i) for i in [7,3,4,5]]==[b-a,1920,1080,60]
    v.release()
    for p in (w/'program').glob('pr-*.png'):
        k=int(p.stem[3:])
        if not a<=k<b:continue
        cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',f'{(k-a)/60:.9f}','-i',str(src),
             '-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc',
             '-f','rawvideo','-pix_fmt','rgb24','pipe:1']
        master=Image.frombytes('RGB',(1920,1080),subprocess.check_output(cmd))
        errors.append((k,np.abs(region(image(k))-region(master)).mean()))
assert len(errors)==16 and max(d for k,d in errors)<4,errors

ks=[(107672,'俯冲前'),(107825,'第六节最后一句收尾'),(107930,'切入断面'),
    (107995,'断面标题'),(108099,'凝胶飞出'),(108296,'回望门面')]
sheet=Image.new('RGB',(1440,600),'#17191c')
draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
for i,(k,label) in enumerate(ks):
    x=i%3*480;y=i//3*300
    sheet.paste(image(k).resize((480,270),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+8,y+273),tc(k)+'   '+label,fill='white',font=font)
sheet.save(w/'俯冲与调速_PR实帧.jpg',quality=94)
print('Midpoint',round(fraction*100,4),'percent; image validation',round(max(d for k,d in errors),3),
      '; all 387 frames of the three retimed sections individually distinct.')
