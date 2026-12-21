import sys,json
from pathlib import Path
from PIL import Image
import numpy as np
sys.path.insert(0,'tmp/line-sync-1204')
from examine import *
w=Path('tmp/chapter-five-acceleration')
prior=get(w/'before-shots.prproj')
assert len(caps)==len(lines)==490 and caps==lines and strip_brackets(''.join(old_doc))==''.join(lines)
assert starts[260:264]==[73636,73973,74119,74339]
assert prior[:260]==rows[:260] and prior[263:]==rows[263:]
assert [t.splitlines()[2] for t in srt.read_text('utf-8-sig').strip().split('\n\n')]==lines
shared=Path('tmp/chapter-five-markers/verify.py')
d={'__file__':str(shared)}
exec(shared.read_text('utf8').split('before=track_info(')[0],d)
prev=d['track_info'](w/'before-shots.prproj');curr=d['track_info'](project)
for key,v in prev.items():
 if key==('传送门','CaptionDataClipTrack','0','ClipItems'):continue
 if key[0]=='传送门' and key[1]=='VideoClipTrack' and key[2] in ('1','2') and key[3]=='ClipItems':
  extra=[r for r in curr[key] if r not in v];assert len(extra)==1 and [r for r in curr[key] if r not in extra]==v
  assert (int(extra[0][0])//T,int(extra[0][1])//T)==((73048 if key[2]=='1' else 73973),74529)
 else:assert curr[key]==v,key
def getim(stage,t):
 im=Image.open(w/f'{stage}-proof-{t}.png').convert('RGB')
 return np.asarray(im)
for t in [73048,73058,73068,73490,74528]:
 before=getim('before',t);after=getim('after',t)
 region=np.s_[965:1044,250:1670];a=before[region];b=after[region];mask=a.min(axis=2)>246
 assert mask.sum()>5000 and np.array_equal(a[mask],b[mask]),t
 if t in (73048,74528):assert np.array_equal(before,after)
for t in (73068,73985,74050):
 im=getim('after',t);assert np.median(im[8:11,100:1750])>245
for t in [64886,65069,65156,65348,65736,65860,66054,71300,71588,71849]:
 src=(w if t<70000 else w.parent/'chapter-five-comoving-charts')/'delivery'/f'f{t-(64586 if t<70000 else 71188):04d}.jpg'
 def small(im):return np.asarray(im.convert('RGB').crop((0,0,1920,926)).resize((600,290)),float)
 with Image.open(src) as f, Image.open(w/f'after-proof-{t}.png') as frame:
  err=np.abs(small(f)-small(frame)).mean();assert err<4,(t,err)
print('Verified 490 captions, all fixed cue/timeline boundaries, 9 render links, tip entry, frame border, undimmed subtitle highlights and fade endpoints.')
