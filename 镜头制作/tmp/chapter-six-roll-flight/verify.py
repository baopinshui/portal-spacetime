import gzip
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
import imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw
from build import w,old,root,start,seam,end,checks

prior=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(prior))
from captions import captions
code=(prior/'verify.py').read_text('utf8')
ns=dict(gzip=gzip,E=ET)
exec(code[code.index('def track_rows'):code.index('def rgb(')],ns)
before=w/'before.prproj';project=root/'剪辑/传送门.prproj'
rows=ns['track_rows'](project)
rows.remove(('传送门','VideoClipTrack','0','ClipItems',seam*4233600000,end*4233600000))
assert rows==ns['track_rows'](before)
cap=captions(project);assert cap==captions(before)
assert [(a,b) for a,b,_ in cap if start<=a<end]==[(start,96508),(96508,96772),(96772,seam),(seam,end)]

state=json.loads((w/'delivery/scene.json').read_text('utf8'))
entry,exit=state['events']
assert entry['chart']==2 and exit['chart']==0 and entry['k']<exit['k']<716
assert state['seamDist']>3 and abs(state['exitSpeed']-.205)<1e-7 and state['tangentialMomentum']<1e-7
sample=dict(state['samples']);B=np.array([8.9,4.236822862480147,-10.68]);normal=np.array([.5735764363510464,0,-.8191520442889916])
previous=0
for k in [620,690,716,780,866,1084]:
    s=sample[k];d=np.array(s['state']['q'])-B;dist=np.linalg.norm(d)
    assert dist>previous;previous=dist
    L=np.dot(normal,np.cross(d,s['U'][1:]));assert abs(L)<1e-7
    if k>=866:
        target=-d/dist;local=np.array([e[0]+np.dot(target,e[1:]) for e in s['E']])
        assert local[2]/np.linalg.norm(local)>.9999

matte=w/'matte';matte.mkdir(exist_ok=True)
early=[k for k in checks if 0<=k<716]
selected='+'.join(f'eq(n,{k+24})' for k in early)
mov=root/'剪辑/视频/第六节_滚转门的守恒律化简.mov'
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-i',str(mov),
                '-vf',f"select='{selected}'",'-fps_mode','vfr','-pix_fmt','rgba',str(matte/'m%03d.png')],check=True)
def pr(k):
    return Image.open(w/'program'/f'pr-{start+k}.png').convert('RGB')
def rgb(im):
    return np.asarray(im.crop((0,0,1920,928)).resize((480,232)),float)
scores=[]
for k in checks:
    actual=pr(k)
    if k==-1:
        expect=Image.open(old/'program'/f'pr-{start+k}.png').convert('RGB')
    else:
        expect=Image.open(w/'delivery'/f'f{k:04d}.jpg').convert('RGB')
        if k in early:
            m=np.asarray(Image.open(matte/f'm{early.index(k)+1:03d}.png').convert('RGBA'),np.float32)/255
            native=np.interp(k,[0,701,704,708,712,715],[1,1,.94,.50,.06,0])
            a=m[:,:,3:]*native
            plate=np.asarray(expect,np.float32)/255
            combined=((1-a)*plate**2.4+a*m[:,:,:3]**2.4)**(1/2.4)
            expect=Image.fromarray(np.rint(combined*255).astype('uint8'))
    scores.append((k,round(float(np.abs(rgb(expect)-rgb(actual)).mean()),2)))
assert max(s for _,s in scores)<5,scores
out=Image.new('RGB',(1440,3*427),'#191c20');draw=ImageDraw.Draw(out)
for i,k in enumerate((105,390,550,716,880,1084)):
    x=i%2*720;y=i//2*427;n=start+k
    out.paste(pr(k).resize((720,405),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+8,y+408),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}',fill='white')
out.save(w/'滚转穿门与回望出口实帧.jpg',quality=95)
print('Verified',len(scores),'program frames; max mean pixel difference',max(s for _,s in scores))
