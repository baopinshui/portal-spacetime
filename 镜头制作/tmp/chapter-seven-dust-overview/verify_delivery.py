from pathlib import Path
import sys, gzip, xml.etree.ElementTree as ET
from collections import Counter
import cv2
import imageio_ffmpeg,subprocess
import numpy as np
from PIL import Image,ImageDraw

w=Path(__file__).resolve().parent
root=w.parents[1]
stage=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(stage))
from captions import captions
src=(stage/'verify.py').read_text(encoding='utf8')
ns={'E':ET,'gzip':gzip}
exec(src[src.index('def track_rows'):src.index('def rgb')],ns)
rows=ns['track_rows']
before=w/'before.prproj';after=root/'剪辑/传送门.prproj'
old,new=Counter(rows(before)),Counter(rows(after))
T=4233600000
assert not old-new
assert new-old==Counter([('传送门','VideoClipTrack',str(v),'ClipItems',111663*T,112166*T) for v in range(2)]),new-old
capt=captions(after)
assert capt==captions(before)
print([r for r in capt if 111663<=r[0]<112166])
def rgb(f):
    return np.asarray(Image.open(w/f'PR-{f}.png').convert('RGB'))
def mean(a,b):
    return float(np.abs(a.astype(float)-b.astype(float)).mean())
print('前后接缝像素平均差',mean(rgb(111662)[:930],rgb(111663)[:930]))
assert mean(rgb(111662)[:930],rgb(111663)[:930])<5
v=cv2.VideoCapture(str(root/'剪辑/视频/第七节_翻转尘埃双门全景回放_无雾.mp4'))
def encoded_rgb(path,f,matrix,size):
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',f'{f/60:.9f}','-i',str(path),'-frames:v','1','-vf','scale=in_color_matrix='+matrix+':in_range=tv:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    return np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(size[1],size[0],3)
for f in [111723,111888,112016,112106]:
    v.set(cv2.CAP_PROP_POS_FRAMES,f-111663)
    ok,bgr=v.read();assert ok
    im=rgb(f)
    sample=im[118:918,203:1717]
    source=encoded_rgb(root/'剪辑/视频/第七节_翻转尘埃双门全景回放_无雾.mp4',f-111663,'bt709',(1546,872))[14:814,16:1530]
    original=encoded_rgb(w/'foreground-clean.mp4',f-111663,'bt601',(1920,1080))
    crop_error=mean(source,original[84+11:84+811,190+13:190+1527])
    assert crop_error<3.5,('裁切核验',crop_error)
    diff=mean(sample,source)
    border=[im[105,190:1730].mean(),im[112:916,188].mean()]
    print('前景验证',f,round(diff,2),[round(float(x),1) for x in border])
    assert diff<12 and min(border)>225
v.release()
times=[111663,111679,111723,111888,112016,112106]
sheet=Image.new('RGB',(1440,584),'#222222')
d=ImageDraw.Draw(sheet)
for j,f in enumerate(times):
    x=j%3*480;y=j//3*292
    sheet.paste(Image.fromarray(rgb(f)).resize((480,270),Image.Resampling.LANCZOS),(x,y))
    d.text((x+5,y+273),f'{f//216000:02d}:{f//3600%60:02d}:{f//60%60:02d}:{f%60:02d}',fill='white')
sheet.save(w/'PR回放核对.jpg',quality=93)
