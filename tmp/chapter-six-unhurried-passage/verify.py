import gzip,json,sys
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image
from install_media import w,cache,proof,offsets,project

base=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(base))
from captions import captions
src=(base/'verify.py').read_text('utf8')
exec(src[src.index('def track_rows'):src.index('before=w/')])
before=w/'before.prproj';after=project/'传送门.prproj';T=4233600000
tracks=track_rows(before)
tracks.remove(('传送门','VideoClipTrack','0','ClipItems',82320*T,82507*T))
tracks.append(('传送门','VideoClipTrack','0','ClipItems',82320*T,82707*T))
assert sorted(tracks)==track_rows(after) and captions(before)==captions(after)
cap=int((w/'live.txt').read_text('utf-8-sig').splitlines()[0])
assert 82707<=cap==82714
original=json.loads((w.parent/'chapter-six-static-return/route.json').read_text('utf8'))
new=json.loads((w/'route.json').read_text('utf8'))
a,b=original['audit'],new['audit']
assert b['exitFrame']-b['entryFrame']==156 and a['exitFrame']-a['entryFrame']==45
assert original['frames'][:270]==new['frames'][:270]
assert all(v['tau']>u['tau'] for u,v in zip(new['frames'],new['frames'][1:]))
assert len(new['frames'])==671 and abs(new['frames'][-1]['tau']-original['frames'][-1]['tau'])<1e-8
assert np.linalg.norm(np.subtract(new['frames'][-1]['state']['q'],original['frames'][-1]['state']['q']))<1e-5
assert max(abs(b[k]-.16) for k in ('entrySpeed','exitSpeed'))<1e-7
errs=[]
for i in offsets:
    actual=proof/f'pr-{82036+i}.png'
    expected=cache/'cache/full'/f'f{1504+i:04d}.jpg'
    err=abs(rgb(actual)-rgb(expected)).mean();assert err<4,(i,err);errs.append(err)
print('Checked',len(errs),'Premiere frames; transit frames',45,156,'timeline end',82707,'playhead',cap)
