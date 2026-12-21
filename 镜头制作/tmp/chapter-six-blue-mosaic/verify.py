import gzip
import sys
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
from revise import cache,checks,w,start,project

shared=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions
s=(shared/'verify.py').read_text('utf8')
exec(s[s.index('def track_rows'):s.index('before=w/')])
before=w/'before.prproj';after=project/'传送门.prproj'
assert track_rows(before)==track_rows(after) and captions(before)==captions(after)
for k in checks:
    actual=cache/'program'/f'pr-{start+k}.png'
    expected=cache/'desk'/f'f{k:04}.jpg' if k<556 else cache/'bridge/desk'/f'f{k-556:04}.jpg'
    delta=abs(rgb(actual)-rgb(expected)).mean()
    assert delta<4,(k,delta)
sizes=[]
for k in (210,225,241,257,299,420):
    im=np.asarray(Image.open(cache/'program'/f'pr-{start+k}.png').convert('RGB'),float)
    profile=im[590:660,950:1095].mean(axis=0)
    jumps=np.abs(np.diff(profile,axis=0)).max(axis=1)
    strongest=np.argsort(jumps)[-2:]
    observed=abs(int(strongest[0])-int(strongest[1]))
    t=min(1,(k-183)/116)
    expected=1+int(39*t*t*(3-2*t)+.5)
    assert abs(observed-expected)<=1,(k,observed,expected)
    sizes.append(observed)

# The outgoing paper and the first frame of the following shot use the same coarse mosaic.
def blue(k):
    im=Image.open(cache/'program'/f'pr-{start+k}.png').convert('RGB')
    return np.asarray(im.crop((948,540,1095,922)),float)
assert abs(blue(555)-blue(556)).mean()<3
print('Verified',len(checks),'Premiere frames. Observed cell widths:',sizes)
