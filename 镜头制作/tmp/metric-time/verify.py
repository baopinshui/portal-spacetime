from pathlib import Path
import time
from PIL import Image,ImageDraw
import numpy as np
d=Path('tmp/metric-time')
def read(n):
 for i in range(100):
  try:
   im=Image.open(d/f'pr{n}.png').convert('RGB');im.load();return im
  except OSError:time.sleep(.18)
 raise IOError(n)
a,b=[np.asarray(read(k).resize((480,270)),dtype=float)[:224] for k in (13067,13068)]
print('Join mean error',abs(a-b).mean());assert abs(a-b).mean()<2
sheet=Image.new('RGB',(960,540))
for k in (13240,13714):
 read(k).resize((960,540)).save(d/f'预览{k}.jpg',quality=95)
