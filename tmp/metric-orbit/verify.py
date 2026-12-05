from pathlib import Path
from PIL import Image
import time,numpy as np
d=Path('tmp/metric-orbit')
def frame(k):
 for _ in range(80):
  try:
   im=Image.open(d/f'pr{k}.png').convert('RGB');im.load();return im
  except OSError:time.sleep(.2)
 raise IOError(k)
a,b=[np.asarray(frame(k).resize((480,270)),dtype=float)[:229] for k in [13714,13715]]
print('cut mean luma-channel difference',abs(a-b).mean());assert abs(a-b).mean()<2
out=Image.new('RGB',(1200,338))
for i,k in enumerate([13985,14381]):
 im=frame(k);im=im.resize((600,338),Image.Resampling.LANCZOS);out.paste(im,(600*i,0))
out.save(d/'完整曲面与绕转.jpg',quality=96)
