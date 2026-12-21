# coding: utf-8
from pathlib import Path
import sys,gzip,json
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image,ImageDraw
from sequence import w,start,end,table,checks
shared=w.parent/'chapter-six-intuition';sys.path.insert(0,str(shared))
from captions import captions
src=(shared/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E)
exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
before=w/'before.prproj';after=w.parents[1]/'剪辑/传送门.prproj'
rows=ns['track_rows'](after)
for v,a,b,n in table:rows.remove(('传送门','VideoClipTrack',str(v),'ClipItems',a*4233600000,b*4233600000))
assert rows==ns['track_rows'](before);assert captions(after)==captions(before)
assert [(a,b) for a,b,t in captions(after) if start<=a<end]==list(zip([99946,100341,100554,100766,101018,101387,101678,102047,102273,102642,102919],[100341,100554,100766,101018,101387,101678,102047,102273,102642,102919,103236]))
im=lambda k:Image.open(w/'final-program'/f'pr-{start+k}.png').convert('RGB')
frames=[im(k) for k in checks]
assert all(x.size==(1920,1080) for x in frames)
def reduced(p):return np.asarray(p.crop((0,0,1920,920)).resize((384,184)),float)
for k in [0,2748,2910,3075,3289]:
    err=np.abs(reduced(im(k))-reduced(Image.open(w/'full'/f'f{k:04d}.jpg'))).mean();assert err<4.5,(k,err)
audit=json.load(open(w/'full/scene.json'));last=audit['samples'][-1]
for i,m in enumerate(last['mouths']):
    assert np.linalg.norm(m['frame'][0][1:])<.0008
    if i==0:
        spin=m['control']['w'];assert abs(spin[1]-.156)<.002 and np.linalg.norm(np.delete(spin,1))<.004
        assert np.dot(m['frame'][2][1:],[0,1,0])>.99999
    else:assert np.linalg.norm(m['control']['w'])<.003
def sheet(keys,name,nx,width):
    nx=int(nx);height=width*9//16;canvas=Image.new('RGB',(nx*width,((len(keys)+nx-1)//nx)*(height+26)),'#171a20');d=ImageDraw.Draw(canvas)
    for j,k in enumerate(keys):
        n=start+k;x=(j%nx)*width;y=(j//nx)*(height+26);canvas.paste(im(k).resize((width,height),Image.Resampling.LANCZOS),(x,y))
        d.text((x+7,y+height+4),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}',fill='white')
    canvas.save(w/name,quality=93)
sheet([190,473,650,808,994,1120,1478,1811,2160,2748,2910,3289],'回顾与局域构造实帧.jpg',3,480)
sheet([190,808,994,1478,1811,2160,2748,3289],'剪辑预览.jpg',2,720)
print(len(frames),'Premiere frames; camera, clocks, 6 media intervals and all captions verified.')

