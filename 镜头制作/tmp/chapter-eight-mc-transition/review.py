from base import *
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
import numpy as np
def path(k):return d/(('pr-' if k<123858 else 'out-')+str(k)+'.png')
def pix(k):return np.asarray(Image.open(path(k)).convert('RGB'))
cuts=(123756,124272)
files=[d/'disk.prproj',d/'before.prproj',d/'entrance.prproj',pr]
items=contents(pr);cs=captions(pr)
for f in files[:-1]:
 assert contents(f)==items and captions(f)==cs
print('unchanged tracks',sum(items.values()),'captions',len(cs),flush=True)
for k in [123756,123778]:assert (d/f'out-{k}.png').read_bytes()==path(k).read_bytes() or np.abs(np.asarray(Image.open(d/f'out-{k}.png').convert('RGB')).astype('i2')-pix(k)).mean()<.1
bg0=pix(123755).astype('i2')
mont=Image.new('RGB',(4*400,4*225))
for j,c in enumerate(cuts):
 refs=[pix(c-66)[973:].astype('i2'),pix(c+100)[973:].astype('i2')]
 def check(k):
  p=pix(k);ref=refs[int(k>=c)]
  assert np.abs(p[973:]-ref).mean()<.1,k
  assert np.abs(p[:968,:115]-bg0[:968,:115]).mean()<.5,k
  if c-1<=k<=c+6:assert np.abs(p[:968]-bg0[:968]).mean()<.5,k
  return p[87:90,490:1400].mean()
 with ThreadPoolExecutor(max_workers=4) as ex:cols=list(ex.map(check,range(c-66,c+102)))
 print('rim',c,np.round(cols[31:105:3],1))
 assert max(np.diff(cols[31:66]))<1 and min(np.diff(cols[66:105]))>-1
 assert max(cols[65:73])<100 and min(cols[0:32]+cols[104:168])>253
 for i,dt in enumerate([-40,-26,-16,-6,0,17,26,48]):
  im=Image.open(path(c+dt));mont.paste(im.resize((400,225),Image.Resampling.LANCZOS),(i%4*400,(j*2+i//4)*225))
for k in [123796,124000,124058,124059,124145,124443,124455]:
 ref=np.asarray(Image.open((old if k<124272 else old.parent/'chapter-eight-pocket-return')/f'pr-{k}.png').convert('RGB'))
 diff=np.abs(pix(k).astype('i2')-ref).mean()
 print(k,'vs original',diff)
 assert diff<.5
mont.save(d/'MC小窗首尾过渡.jpg',quality=96,subsampling=0)