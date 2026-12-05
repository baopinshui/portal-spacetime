from pathlib import Path
from PIL import Image
import numpy as np,time
d=Path('tmp/static-observers')
def frame(k):
 for _ in range(80):
  try:return Image.open(d/f'pr{k}.png').convert('RGB')
  except OSError:time.sleep(.2)
 raise IOError(k)
a,b=[np.asarray(frame(k).resize((480,270)),dtype=float)[:228] for k in (14381,14382)]
print('seam difference',abs(a-b).mean());assert abs(a-b).mean()<1.5
# Check the stable spatial-metric formula ink on the dark background and at fade completion.
def light(k):
 im=np.asarray(frame(k));return int((im[95:165,770:1150].min(axis=-1)>217).sum())
print('title bright pixels start, hold, fade, end',[light(k) for k in (13986,14357,14370,14381)])
out=Image.new('RGB',(1000,563))
for j,k in enumerate([14576,14718,14776,14841]):
 out.paste(frame(k).resize((500,281),Image.Resampling.LANCZOS),(500*(j%2),281*(j//2)))
out.save(d/'观察者与测地线.jpg',quality=95)
