from pathlib import Path
import gzip,sys,json,xml.etree.ElementTree as E
import numpy as np
from PIL import Image, ImageDraw
w=Path(__file__).resolve().parent;p=w.parents[1]/'剪辑/传送门.prproj';before=w/'before.prproj'
shared=w.parent/'chapter-six-intuition';sys.path.insert(0,str(shared));from captions import captions
s=(shared/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E);exec(s[s.index('def track_rows'):s.index('def rgb(')],ns)
rows=ns['track_rows'](p);rows.remove(('传送门','VideoClipTrack','0','ClipItems',104443*4233600000,105145*4233600000))
assert rows==ns['track_rows'](before) and captions(before)==captions(p)
data=json.loads((w/'route.json').read_text('utf8'));audit=data['audit']
assert audit['closest']>2.8 and audit['bX']>1.6 and audit['aX']>1 and audit['endDist']>7
assert [(e['k'],e['state']['chart']) for e in audit['events']]==[(310,2),(415,0)]
ks=[-1,0,36,69,231,310,367,415,459,523,622,701]
def reduced(im):
    return np.asarray(im.crop((0,0,1920,925)).resize((480,232)),float)
def pr(k):
    im=Image.open(w/'program'/('pr-'+str(104443+k)+'.png')).convert('RGB')
    assert im.size==(1920,1080)
    return im
for k in ks[1:]:
    error=abs(reduced(Image.open(w/'full'/f'f{k:04d}.jpg'))-reduced(pr(k))).mean()
    assert error<6,(k,error)
assert abs(reduced(pr(-1))-reduced(pr(0))).mean()<7
out=Image.new('RGB',(3*478,3*293),'#191c1e');d=ImageDraw.Draw(out)
for j,k in enumerate([0,36,69,231,310,367,459,523,701]):
    x=j%3*478;y=j//3*293;frame=104443+k
    out.paste(pr(k).resize((478,269),Image.Resampling.LANCZOS),(x,y));d.text((x+5,y+272),f'00:{frame//3600:02}:{frame//60%60:02}:{frame%60:02}')
out.save(w/'穿越视界PR实帧.jpg',quality=93)
print('Verified 12 program frames and all sequence edits.',audit['endDist'])
