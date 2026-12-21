from build import *
from collections import Counter
import gzip
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
sys.path.insert(0,str(d.parent/'chapter-six-intuition'))
from captions import captions
s=(d.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
exec(s[s.index('def contents'):s.index('def alpha')])
old=d/'install-before.prproj'
proj=root/'剪辑/传送门.prproj'
before=contents(old);after=contents(proj)
assert (after-before)==Counter(video_row(v,l,r,n) for v,l,r,n,*_ in rows) and not (before-after),(after-before,before-after)
assert captions(old)==captions(proj)==captions(d/'before.prproj')
print('Changed clips',after-before, 'unchanged captions',len(captions(proj)))
sample=sorted(d.glob('pr-*.png'));assert len(sample)==12,len(sample)
montage=Image.new('RGB',(1440,4*270))
for j,f in enumerate(sample):
 im=Image.open(f).convert('RGB')
 assert im.size==(1920,1080)
 montage.paste(im.resize((480,270),Image.Resampling.LANCZOS),(j%3*480,j//3*270))
 fno=int(f.stem[3:]);p=np.asarray(im).astype('i2')
 if j==0:top=p[:82];bottom=p[964:977];left=p[90:946,:118]
 else:
  error=max(np.abs(p[:82]-top).mean(),np.abs(p[964:977]-bottom).mean(),np.abs(p[90:946,:118]-left).mean())
  assert error<1.0,error
 if 123756<=fno<124272:
  assert np.min(p[87:90,130:1790])>245 and np.min(p[956:959,130:1790])>245
  assert np.std(p[205:810,165:1299])>8
  roi=p[264:950,1340:1750]
  assert np.abs(np.diff(roi,axis=1)).max()<16
  if j==1:first=p[87:959,127:1793]
  if j==10:print('Average absolute change in window',np.abs(p[87:959,127:1793]-first).mean())
montage.save(d/'PR核对.jpg',quality=95,subsampling=0)
print('frames verified',len(sample))