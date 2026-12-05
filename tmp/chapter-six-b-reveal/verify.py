from pathlib import Path
import gzip,xml.etree.ElementTree as E
import json,sys
import numpy as np
from PIL import Image
from encode import root,w,start,cuts

prior=w.parent/'chapter-six-a-still'
prev=w.parent/'chapter-six-intuition'
src=(prev/'verify.py').read_text('utf8')
exec(src[src.index('def track_rows'):src.index('before=w/')])
sys.path.insert(0,str(prev))
from captions import captions
offsets=[-1,0,121,122,270,405,406,509,510,537,550,553,554,565,582,592,593,726,798,799,960,1023]
proof=(prior/'proof.jsx').read_text('utf-8-sig')
import re
(w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]',f'var frames={[start+k for k in offsets]}',proof.replace('chapter-six-a-still','chapter-six-b-reveal')),'utf-8-sig')
if '--prepare' in sys.argv:sys.exit()
before=w/'before.prproj';after=root/'剪辑/传送门.prproj'
cap=captions(before)
assert captions(after)==cap
rows=track_rows(after)
for a,b,name in cuts[1:]:
    rows.remove(('传送门','VideoClipTrack','0','ClipItems',(start+a)*4233600000,(start+b)*4233600000))
assert track_rows(before)==rows
for a,b,n in cuts:assert any((start+a,start+b)==x[:2] for x in cap)
aud=json.loads((w/'delivery/scene.json').read_text('utf8'))['transitAudit']
assert len(aud['interiors'])>=2
first,last=aud['atLand'],aud['lastHold']
assert first['state']==last['state'] and first['E']==last['E']
assert abs(last['T']-first['T']-.074*(1023-593))<1.e-6
errs=[]
for k in offsets:
    expected=(prev/'delivery/f1052.jpg') if k<0 else ((prior if k<406 else w)/'delivery'/f'f{k:04d}.jpg')
    err=float(abs(rgb(w/f'pr-{start+k}.png')-rgb(expected)).mean());errs.append(err)
    assert err<5,(k,err)
for f in sorted((w/'probe').glob('f*.png')):
    im=np.asarray(Image.open(f),int)
    h,width=im.shape[:2];y,x=np.ogrid[:h,:width]
    mid=h/2+44*width/1920
    native=im[:,:,2]==255
    freq=(im[:,:,0]*256+im[:,:,1])/16384
    bands=[]
    for pos in (.38,.5,.62):
        mask=(abs(x-width*pos)<width*.007)&(abs(y-mid)<width*.014)
        assert native[mask].mean()>.95
        bands.append(round(float(np.median(freq[mask&native])),4))
    assert min(bands)<.94 and max(bands)>1.07 and abs(bands[1]-1)<.03,(f,bands)
    print(f.stem,bands)
assert len(list((w/'probe').glob('f*.png')))>=4
print(len(cap),'captions, existing track intervals and',len(errs),'Premiere program frames verified. Max mean RGB error',round(max(errs),3))
