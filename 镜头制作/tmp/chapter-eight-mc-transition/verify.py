from base import *
from PIL import Image
import numpy as np
before=d/'before.prproj'
assert captions(before)==captions(pr)==captions(d/'disk.prproj')
assert contents(before)==contents(pr)==contents(d/'disk.prproj')
print('unchanged track items',sum(contents(pr).values()),'captions',len(captions(pr)),flush=True)
def path(n):return d/f'pr-{n}.png'
frames=list(range(123690,123858))+[124271,124272]
missing=[n for n in frames if not path(n).is_file()]
if missing:print('missing',len(missing),missing[0],missing[-1]);sys.exit(2)
sample=[123714,123728,123738,123748,123755,123756,123762,123772,123778,123787,123796,123841]
mont=Image.new('RGB',(1440,4*270))
for j,k in enumerate(sample):
 im=Image.open(path(k));mont.paste(im.resize((480,270),Image.Resampling.LANCZOS),(j%3*480,j//3*270))
mont.save(d/'MC小窗过渡检查.jpg',quality=95,subsampling=0)
colors=[]
for k in frames:
 im=np.asarray(Image.open(path(k)).convert('RGB'))
 if k==frames[0]:base=im[:968,:118].astype('i2');cap=im[973:].copy()
 if k==123756:cap=im[973:].copy()
 if k<124272:
  assert np.abs(im[973:].astype('i2')-cap).mean()<.1,k
  assert np.abs(im[:968,:118].astype('i2')-base).mean()<1,k
 if k in (123755,123756,123762):
  if k==123755:desk=im[:968].astype('i2')
  else:print(k,'desk change',np.abs(im[:968]-desk).mean());assert np.abs(im[:968]-desk).mean()<.3
 colors.append(im[87:90,490:1400].mean())
 if k in (123796,124271,124272):
  ref=np.asarray(Image.open(old/path(k).name).convert('RGB'))
  print(k,'vs original',np.abs(im.astype('i2')-ref).mean())
  assert np.abs(im.astype('i2')-ref).mean()<.3
print('rim brightness',np.round(colors[31:105:3],1))
assert max(np.diff(colors[31:66]))<1 and min(np.diff(colors[66:105]))> -1
assert min(colors[65:73]) < 100 and min(colors[0:32]+colors[104:168])>253
print('verified',len(frames))