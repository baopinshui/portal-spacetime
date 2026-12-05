from pathlib import Path
import time
import numpy as np
from PIL import Image
p=Path(__file__).resolve().parent
base=p.parent/'chapter-five-markers/verify.py'
ns={'__file__':str(base)}
exec(base.read_text('utf8').split('before=track_info(')[0],ns)
assert ns['track_info'](p/'before.prproj')==ns['track_info'](Path('剪辑/传送门.prproj'))
def small(img):return np.asarray(img.crop((0,0,1920,900)).resize((640,300),Image.Resampling.LANCZOS),float)
for k in (407,425,458,493,529,538,554):
 for _ in range(45):
  try:
   with Image.open(p/f'pr-{k}.png') as f: got=f.convert('RGB')
   break
  except OSError:time.sleep(.20)
 with Image.open(p/'delivery'/f'f{k:04d}.jpg') as f: ref=small(f)
 mae=np.abs(small(got)-ref).mean()
 assert mae<4,(k,mae)
 if 425<=k<=529:
  white=np.asarray(got)[400:680,840:1080,:].min(axis=2)>225
  y,x=np.nonzero(white)
  center=(840+(x.max()+x.min())/2,400+(y.max()+y.min())/2)
  assert np.max(np.abs(np.subtract(center,[960,540])))<=2,(k,center)
  print('PR',k,'visible glyph center',center,'error',round(mae,2))
print('Timing and captions match the saved original.')
