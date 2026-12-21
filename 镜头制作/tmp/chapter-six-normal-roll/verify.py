import gzip
import json
import sys
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw
from build import w,old,root,start,end,lead,checks
from media import sheet,card

prior=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(prior))
from captions import captions
src=(prior/'verify.py').read_text('utf8')
ns=dict(gzip=gzip,E=ET)
exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
project=root/'剪辑/传送门.prproj'
before=w/'before.prproj'
rows=ns['track_rows'](project)
def interval(track,a,b):
    return ('传送门','VideoClipTrack',str(track),'ClipItems',a*4233600000,b*4233600000)
for row in [interval(0,start,end),interval(1,start-lead,end),interval(1,94706,start-lead)]:
    rows.remove(row)
oldrows=ns['track_rows'](before)
oldrows.remove(interval(1,94706,start))
assert sorted(rows)==sorted(oldrows)
assert captions(project)==captions(before)
assert [(a,b) for a,b,_ in captions(project) if start<=a<end]==[(start,96508),(96508,96772),(96772,end)]

def program(k):
    im=Image.open(w/'program'/f'pr-{start+k}.png').convert('RGB')
    assert im.size==(1920,1080)
    return im
def reduce(im):
    return np.asarray(im.crop((0,0,1920,928)).resize((480,232)),float)
scores=[]
for k in checks:
    here=program(k)
    raw=(old/'delivery'/f'f{2014+k:04d}.jpg') if k<0 else w/'delivery'/f'f{k:04d}.jpg'
    plate=np.asarray(Image.open(raw).convert('RGB'),dtype=np.float32)/255
    overlay=np.asarray(card if k<-lead else sheet(k),dtype=np.float32)/255
    alpha=overlay[:,:,3:]
    rgb=(plate**2.4*(1-alpha)+overlay[:,:,:3]**2.4*alpha)**(1/2.4)
    comp=Image.fromarray(np.rint(rgb*255).astype('uint8'))
    err=abs(reduce(comp)-reduce(here)).mean()
    scores.append((k,round(float(err),2)))
print('Premiere composites',scores)
assert max(v for _,v in scores)<5
samples=json.loads((w/'delivery/scene.json').read_text('utf8'))['samples']
for pose in samples:
    if pose['k']>=145:assert pose['face']>.99999 and pose['omega']==[0,0,.18]
pic=Image.new('RGB',(1440,3*427),'#16191c')
draw=ImageDraw.Draw(pic)
for i,k in enumerate([-24,20,125,275,390,560]):
    n=start+k;x=i%2*720;y=i//2*427
    pic.paste(program(k).resize((720,405),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+8,y+408),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}',fill='white')
pic.save(w/'法向滚转与守恒律推导实帧.jpg',quality=95)
print('Verified',len(checks),'Premiere exports, three caption spans and adjoining edits.')
