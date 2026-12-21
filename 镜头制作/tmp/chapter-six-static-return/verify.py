from pathlib import Path
import json,gzip,sys
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
from install_media import w,cache,proof,offsets,project
prev=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(prev))
from captions import captions
src=(prev/'verify.py').read_text('utf8')
exec(src[src.index('def track_rows'):src.index('before=w/')])
before=w/'before.prproj';after=project/'传送门.prproj'
actual=track_rows(after)
for a,b,_,_ in __import__('install_media').cuts:
    actual.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
assert actual==track_rows(before) and captions(before)==captions(after)
route=json.loads((w/'route.json').read_text('utf8'));p=route['frames'];a=route['audit'];n=a['releaseFrame']
assert len(p)==471 and all(v['mode']=='static' and v['U']==[1,0,0,0] for v in p[:n])
assert all(v['mode']=='free' for v in p[n:])
assert np.linalg.norm(np.array(p[n-1]['state']['q'])-p[n-8]['state']['q'])<1e-4
assert a['releaseAlignment']>1-1e-10 and max(abs(a[k]-.16) for k in ['entrySpeed','exitSpeed'])<1e-7
assert all(u['tau']<v['tau'] and u['T']<v['T'] for u,v in zip(p,p[1:]))
assert p[a['entryFrame']-1]['state']['chart']==2 and p[a['exitFrame']-1]['state']['chart']==0 and p[a['exitFrame']-1]['state']['q'][0]>7
errors=[]
for i in offsets:
    if i<0:
        base=Path((w.parent/'chapter-six-level-entry/cachedir.txt').read_text('utf8'))/'cache/full'
    else:base=cache/'cache/full'
    err=abs(rgb(proof/f'pr-{82036+i}.png')-rgb(base/f'f{1504+i:04d}.jpg')).mean()
    assert err<4,(i,err);errors.append(err)
sheet=Image.new('RGB',(1200,450))
for j,i in enumerate([0,64,123,175,286,359]):
    with Image.open(proof/f'pr-{82036+i}.png') as im:
        sheet.paste(im.resize((400,225),Image.Resampling.LANCZOS),(j%3*400,j//3*225))
sheet.save(w/'PR回撤与起飞.jpg',quality=94)
print('Verified',len(errors),'program frames; max mean error',round(max(errors),3))
