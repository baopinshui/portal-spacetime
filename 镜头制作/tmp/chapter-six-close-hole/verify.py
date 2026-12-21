import gzip
import sys
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
from revision import w,c,old,start,checks,project,json

shared=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions
text=(shared/'verify.py').read_text('utf8')
exec(text[text.index('def track_rows'):text.index('before=w/')])
before=w/'before.prproj'
after=project/'传送门.prproj'
assert track_rows(before)==track_rows(after) and captions(before)==captions(after)
errs=[]
for k in checks:
    f=f'f{k:04}.jpg'
    program=c/'program'/f'pr-{start+k}.png'
    delta=abs(rgb(program)-rgb(c/'composite'/f)).mean()
    assert delta<4,(k,delta)
    errs.append(delta)
    a=np.asarray(Image.open(c/'composite'/f))[:,:956,:]
    b=np.asarray(Image.open(old/'composite'/f))[:,:956,:]
    if k>=75:assert np.abs(a.astype(float)-b).mean()<.12
    if k>=100:
        x,y=json.loads((c/'desk'/(f+'.json')).read_text())['where']
        assert 90<x<890 and 180<y<815,(k,x,y)

def glyph_width(p,metadata):
    x,y=map(round,json.loads(metadata.read_text())['where'])
    im=Image.open(p)
    x+=im.width-960
    area=np.asarray(im.convert('RGB').crop((x-70,y-70,x+70,y+70)))
    yy,xx=np.where(area.max(axis=2)<60)
    return max(np.ptp(xx),np.ptp(yy))

k=422;f=f'f{k:04}.jpg'
ratio=glyph_width(c/'program'/f'pr-{start+k}.png',c/'desk'/(f+'.json'))/glyph_width(old/'program'/f'pr-{start+k}.png',old/'desk'/(f+'.json'))
assert 1.65<ratio<2.3,ratio
print('Verified',len(errs),'program frames. Peak MAE',round(max(errs),3),'turnaround magnification',round(ratio,2))
