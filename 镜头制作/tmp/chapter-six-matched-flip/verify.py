from pathlib import Path
import gzip,sys,json,xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw
from equations import state,frame,height
from build import w,root,start,split,end,checks,cuts

prior=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(prior))
from captions import captions
code=(prior/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=ET)
exec(code[code.index('def track_rows'):code.index('def rgb(')],ns)
project=root/'剪辑/传送门.prproj';before=w/'before.prproj'
rows=ns['track_rows'](project)
for tr,a,b in [(0,start,split),(0,split,end),(1,start,end)]:
    rows.remove(('传送门','VideoClipTrack',str(tr),'ClipItems',a*4233600000,b*4233600000))
assert rows==ns['track_rows'](before)
capt=captions(project)
assert capt==captions(before)
points=[97354,97710,97975,98292,98492,98717,99073,99299]
assert [(a,b) for a,b,t in capt if start<=a<end]==list(zip(points,points[1:]))
audit=json.loads((w/'delivery/scene.json').read_text('utf8'))
assert audit['join']<1e-7 and audit['syncError']<1e-9 and audit['metricError']<1e-9
samples=audit['samples']
eyes=[s for s in samples if s['k']>=100]
assert max(np.linalg.norm(s['v']) for s in eyes)<1e-12 and all(s['q']==eyes[0]['q'] for s in eyes)
assert all(s['a']==0 for s in eyes if s['k']>=1240) and max(np.linalg.norm(s['beta']) for s in eyes)>.2
comparison=dict((k,mean) for k,mean,_ in json.loads((w/'probe/scene.json').read_text('utf8'))['comparison'])
assert all(comparison[k]<.1 for k in [540,704,1040]) and comparison[1467]>10 and comparison[1944]<.1
def program(k):return Image.open(w/'program'/f'pr-{start+k}.png').convert('RGB')
def reduced(im):return np.asarray(im.crop((0,0,1920,925)).resize((480,231)),float)
errors=[]
for k in checks:
    here=program(k);assert here.size==(1920,1080)
    if k<0:expect=Image.open(w.parent/'chapter-six-roll-flight/program'/f'pr-{start-1}.png').convert('RGB')
    else:
        expect=Image.open(w/'delivery'/f'f{k:04d}.jpg').convert('RGB')
        m=np.asarray(frame(*state(k)),np.float32)/255
        plate=np.asarray(expect.crop((0,0,1920,height)),np.float32)/255
        a=m[:,:,3:];co=(plate**2.4*(1-a)+m[:,:,:3]**2.4*a)**(1/2.4)
        expect.paste(Image.fromarray(np.rint(co*255).astype('uint8')),(0,0))
    errors.append(round(float(np.abs(reduced(here)-reduced(expect)).mean()),2))
assert max(errors)<5,errors
out=Image.new('RGB',(1440,4*427),'#191c20');pen=ImageDraw.Draw(out)
for i,k in enumerate((0,191,409,702,1050,1250,1467,1860)):
    x=i%2*720;y=i//2*427;n=start+k
    out.paste(program(k).resize((720,405),Image.Resampling.LANCZOS),(x,y))
    pen.text((x+8,y+408),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}',fill='white')
out.save(w/'同步翻转与法向加速实帧.jpg',quality=95)
print('Verified camera, two native physics checks, 7 captions, 3 clips and',len(checks),'Premiere frames, max MAE',max(errors))
