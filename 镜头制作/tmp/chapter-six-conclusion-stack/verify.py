import gzip
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from build import start,quote,stack,first,second,cross,end,checks,root,w

ref=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(ref))
from captions import captions
src=(ref/'verify.py').read_text('utf8')
ns=dict(gzip=gzip,E=ET)
exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
project=root/'剪辑/传送门.prproj'
rows=ns['track_rows'](project)
for i,a in enumerate([start,quote,first,second,cross]):
    rows.remove(('传送门','VideoClipTrack',str(i),'ClipItems',a*4233600000,end*4233600000))
assert rows==ns['track_rows'](w/'before.prproj')
cap=captions(project)
assert cap==captions(w/'before.prproj')
assert [(a,b) for a,b,_ in cap if start<=a<end]==[(start,quote),(quote,stack),(stack,cross),(cross,end)]
def program(k):return Image.open(w/'program'/f'pr-{start+k}.png').convert('RGB')
def reduced(im):return np.asarray(im.crop((0,0,1920,925)).resize((480,231)),float)
for k in checks:
    im=program(k)
    assert im.size==(1920,1080)
    if 0<=k<=356:
        raw=Image.open(w/'delivery'/f'f{k:04d}.jpg')
        assert abs(reduced(im)-reduced(raw)).mean()<4,k
for k in (418,530,698):
    orig=Image.open(w/'source'/f'pr-{49621+k-356}.png').convert('RGB')
    expected=np.asarray(orig.crop((0,0,1618,1080)).resize((324,216)),float)
    actual=np.asarray(program(k).crop((311,107,1609,973)).resize((324,216)),float)
    error=abs(expected-actual).mean();assert error<4,(k,error)
# Test the two bars of the original chapter-one red cross and distinguish the adjacent uncrossed frame.
def red(im):
    a=np.asarray(im);return (a[:,:,0]>200)&(a[:,:,1]<62)&(a[:,:,2]<62)
mark=Image.open(root/'剪辑/视频/第六节_非惯性门回顾红叉.png').convert('RGBA')
m=np.asarray(mark)
m=(m[:,:,0]>245)&(m[:,:,1]<50)&(m[:,:,2]<50)&(m[:,:,3]>248)
for k,expected in [(976,False),(1059,True),(1293,True)]:
    values=red(program(k).crop((628,167,1308,847)))[m]
    assert (values.mean()>.91 if expected else values.mean()<.15),(k,values.mean())
out=Image.new('RGB',(1280,3*379),'#191c20');pen=ImageDraw.Draw(out)
for i,k in enumerate([38,206,530,817,965,1059]):
    n=start+k;x=i%2*640;y=i//2*379
    out.paste(program(k).resize((640,360),Image.Resampling.LANCZOS),(x,y))
    pen.text((x+7,y+361),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}',fill='white')
out.save(w/'四句结论回顾实帧.jpg',quality=95)
print(len(checks),'Premiere frames, 5 layers and all subtitle intervals verified')
