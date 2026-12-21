from prep import *
from PIL import Image
import numpy as np
import xml.etree.ElementTree as ET
from collections import Counter
import gzip
s=(w.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
exec(s[s.index('def contents'):s.index('def alpha')])
prev=w/'install-before.prproj'
pr=root/'剪辑/传送门.prproj'
old=contents(prev);new=contents(pr)
changed=new-old;deleted=old-new
assert changed==Counter(video_row(v,l,r,n) for v,l,r,n,*_ in rows) and not deleted,(changed,deleted)
assert captions(pr)==captions(prev)==c
print('edits',sum(changed.values()),'removed',sum(deleted.values()),'unchanged cues',len(c))
files=sorted(w.glob('pr-*.png'))
print('images',len(files))
assert len(files)==20
out=Image.new('RGB',(1440,5*202))
for j,file in enumerate(files):
 im=Image.open(file).convert('RGB')
 assert im.size==(1920,1080)
 out.paste(im.resize((360,202),Image.Resampling.LANCZOS),(360*(j%4),202*(j//4)))
 if j==0:oldarr=np.array(im,dtype='f')[:975]
 if j==1:
  err=np.abs(oldarr-np.array(im)[:975]);print('join mean/max',err.mean(),err.max());assert err.mean()<1
 if int(file.stem[3:]) in [123756,124271,124615]:
  assert np.max(np.asarray(im)[:970])<8
 if int(file.stem[3:]) in [124443,124455]:
  a1=np.array(im);red=np.count_nonzero((a1[:,:,0]>215)&(a1[:,:,1]<60)&(a1[:,:,2]<60))
  print(file.name,'red area',red)
  if j==13:assert red<2000
  if j==15:assert red>10000
out.save(w/'PR核对.jpg',quality=96,subsampling=0)
