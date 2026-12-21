import gzip
import json
import sys
import xml.etree.ElementTree as E
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build import w,slow,phase,source_end,front,axis,loc

shared=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions

project=w.parents[1]/'剪辑/传送门.prproj'
backup=w/'before.prproj'
helper=(shared/'verify.py').read_text('utf8')
exec(helper[helper.index('def track_rows'):helper.index('def rgb(')])
before=track_rows(backup);after=track_rows(project)
tick=4233600000
def title_row(end):
    return ('传送门','VideoClipTrack','0','ClipItems',107826*tick,end*tick)
before.remove(title_row(108345));after.remove(title_row(108143))
assert before==after and captions(project)==captions(backup)

movie=[
 ('第六节_双门环绕接实时俯冲.mp4',107400,107826),
 ('第七节_俯冲断面与标题升格.mp4',107826,108143),
 ('第七节_凝胶飞远与回望空门.mp4',108551,108907)]
def image_at(frame):
    return Image.open(w/'program'/f'pr-{frame}.png').convert('RGB')
def small(im):
    return np.asarray(im.crop((0,0,1920,940)).resize((480,235)),float)
for fn,start,end in movie:
    cap=cv2.VideoCapture(str(project.parent/'视频'/fn))
    assert (cap.get(7), cap.get(5), cap.get(3), cap.get(4))==(end-start,60,1920,1080)
    for f in sorted((w/'program').glob('pr-*.png')):
        k=int(f.stem.split('-')[1])
        if start<=k<end:
            cap.set(cv2.CAP_PROP_POS_FRAMES,k-start)
            ok,img=cap.read();assert ok
            # OpenCV's YUV decoder uses a slightly different RGB matrix than PR.
            delta=np.abs(small(Image.fromarray(img[:,:,::-1]))-small(image_at(k))).mean()
            assert delta<8,(k,delta)
    cap.release()
assert small(image_at(108143)).max()<5
assert np.abs(small(image_at(107825))-small(image_at(107826))).mean()<5
poses=json.loads((w/'poses.json').read_text('utf8'))
clock=np.array([p['t'] for p in poses])*60
assert np.allclose(np.diff(clock[:426+98+1]),1)
assert np.diff(clock[426+98:]).min()>0 and np.diff(clock[426+98:]).max()<1
assert np.allclose(np.diff(clock[426+112:]),slow)
frontal=next(r for r in range(317) if phase(r)>=front)
assert frontal==110 and phase(frontal)-phase(frontal-1)<.06
assert np.isclose(clock[-1]/60,.493) and np.allclose(poses[-1]['q'],json.loads((w.parent/'chapter-seven-material-flight/poses.json').read_text('utf8'))[1151]['q'])
assert 'vec3 reference=attr.xyz;' in (w/'shot.html').read_text('utf8')
points=[(107918,'门沿正在切开凝胶'),(107924,'开始升格'),(107936,'正对断面'),(108142,'标题片段末帧')]
sheet=Image.new('RGB',(1280,780),'#17191c')
draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
def tc(f):
    return f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}'
for i,(k,label) in enumerate(points):
    x=i%2*640;y=i//2*390
    sheet.paste(image_at(k).resize((640,360),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+9,y+363),tc(k)+'   '+label,fill='white',font=font)
sheet.save(w/'俯冲与升格_PR实帧.jpg',quality=94)
print('Program frames and tracks verified. Ramp',tc(107924),'front',tc(107936),'exclusive end',tc(108143),'gap to preserved hold',108345-108143)
