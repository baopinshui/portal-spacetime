import gzip,json,sys,xml.etree.ElementTree as E
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from build import w,root,start,end,split,checks

prior=w.parent/'chapter-six-intuition';sys.path.insert(0,str(prior))
from captions import captions
src=(prior/'verify.py').read_text('utf8')
ns=dict(gzip=gzip,E=E)
exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
project=root/'剪辑/传送门.prproj'
rows=ns['track_rows'](project)
rows.remove(('传送门','VideoClipTrack','0','ClipItems',start*4233600000,end*4233600000))
assert rows==ns['track_rows'](w/'before.prproj')
caps=captions(project)
assert caps==captions(w/'before.prproj') and [(a,b) for a,b,_ in caps if start<=a<end]==[(start,split),(split,end)]
audit=json.loads((w/'master/scene.json').read_text('utf8'))
assert 'Vulkan' in audit['renderer']
assert [r['a'] for r in audit['samples'] if r['k']>=62]==[.3 for r in audit['samples'] if r['k']>=62]
assert len(list((w/'master').glob('f*.jpg')))==end-start

def pixels(im):
    return np.asarray(im.convert('RGB').crop((0,0,1920,920)).resize((480,230)),float)

err=[]
for k in checks:
    f=w/'program'/f'pr-{start+k}.png'
    expected=w/'master'/f'f{k:04d}.jpg' if k>=0 else w.parent/'thin-crossing-repair/program'/f.name
    with Image.open(f) as here, Image.open(expected) as original:
        assert here.size==original.size==(1920,1080)
        err.append(np.abs(pixels(here)-pixels(original)).mean())
assert max(err)<5,err
sheet=Image.new('RGB',(1440,3*427),'#171a20')
pen=ImageDraw.Draw(sheet)
for i,k in enumerate([0,65,215,303,450,600]):
    x=i%2*720;y=i//2*427;n=start+k
    with Image.open(w/'program'/f'pr-{n}.png') as im:sheet.paste(im.resize((720,405),Image.Resampling.LANCZOS),(x,y))
    pen.text((x+8,y+408),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}',fill='white')
sheet.save(w/'复合运动实帧.jpg',quality=94)
print('Verified cut, captions and',len(checks),'Premiere frames, peak MAE',round(max(err),3))
