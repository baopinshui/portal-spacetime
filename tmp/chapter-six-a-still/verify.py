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
assert rows==track_rows(before) and captions(after)==cap
audit=json.loads((w/'delivery/scene.json').read_text('utf8'))
assert audit['normalError']<1e-8 and audit['cameraDrift']==0 and audit['angleDrift']==0 and audit['residual']<1e-7
from check_view import check_view
coverage,factors=check_view()
assert audit['heldTurn']<9 and audit['totalTurn']<17 and audit['approachClearance']>.5
ofs=[-1, 0, 85, 121, 122, 245, 253, 259, 266, 270, 274, 281, 292, 302, 405, 406, 475, 592]
errs=[]
for k in ofs:
 f=w/f'pr-{start+k}.png'
 exp=w/'delivery'/f'f{k:04d}.jpg' if k>=0 else prev/'delivery/f1052.jpg'
 errs.append(float(abs(rgb(f)-rgb(exp)).mean()))
assert max(errs)<5,errs
print('Verified',len(errs),'Premiere frames; max mean error',round(max(errs),3),'lowest clear aperture fraction',coverage,'frequency ratios',factors)
print('Boundaries unchanged; captions',len(cap),'held degrees',audit['heldTurn'],'face-on residual',audit['normalError'])
