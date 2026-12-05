from PIL import Image
import numpy as np
from pathlib import Path
d=Path('tmp/time-machine-pass/delivery')
for i in [33,34,35,616,617,618,619,620,621,696,697,698,699,1359,1360,1550,1688,1710,1730,1760,1882,1970,2190]:
 ps=[d/f'f{k:04d}.jpg' for k in [i-1,i]]
 if not all(p.exists() for p in ps):continue
 a,b=[np.asarray(Image.open(p).resize((480,270)),dtype=float) for p in ps]
 print(i,round(abs(a-b).mean(),2))
