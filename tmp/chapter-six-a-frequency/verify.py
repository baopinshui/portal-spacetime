from pathlib import Path
import gzip,xml.etree.ElementTree as E
import json,sys
import numpy as np
from PIL import Image
from encode import root,w,start,cuts
prev=w.parent/'chapter-six-intuition'
src=(prev/'verify.py').read_text('utf-8-sig')
exec(src[src.index('def track_rows'):src.index('before=w/')])
sys.path.insert(0,str(prev))
from captions import captions

cap=captions(w/'before.prproj')
for a,b,_ in cuts:
 assert any(x==start+a and y==start+b for x,y,_ in cap)
before=w/'before.prproj';after=root/'剪辑/传送门.prproj'
rows=track_rows(after)
for a,b,_ in cuts:rows.remove(('传送门','VideoClipTrack','0','ClipItems',(start+a)*4233600000,(start+b)*4233600000))
assert rows==track_rows(before) and captions(after)==cap
audit=json.loads((w/'delivery/scene.json').read_text('utf8'))
assert audit['normalError']<1e-8 and abs(audit['rate']-.16)<1e-8 and audit['residual']<1e-7
factors=[]
for f in sorted((w/'probe').glob('*.png')):
 a=np.array(Image.open(f),dtype=np.int32);d=(256*a[:,:,0]+a[:,:,1])/16384
 y,x=np.indices(d.shape);m=(a[:,:,2]==255)&(abs(y-288)<12)
 values=[]
 for lo,hi in [(364,389),(473,487),(571,596)]:
  roi=d[m&(x>=lo)&(x<hi)];assert len(roi)>300;values.append(float(np.median(roi)))
 assert values[0]>1.15 and abs(values[1]-1)<.01 and values[2]<.9
 factors.append((f.stem,values))
assert len(factors)==4
ofs=[-1,0,42,86,121,122,210,264,405,406,475,592]
errs=[]
for k in ofs:
 f=w/f'pr-{start+k}.png'
 exp=w/'delivery'/f'f{k:04d}.jpg' if k>=0 else prev/'delivery/f1052.jpg'
 errs.append(float(abs(rgb(f)-rgb(exp)).mean()))
assert max(errs)<5,errs
print('Verified',len(errs),'Premiere frames; max mean error',round(max(errs),3),'frequency ratios',factors)
print('Boundaries unchanged; captions',len(cap),'orbit rate',audit['rate'],'face-on residual',audit['normalError'])
