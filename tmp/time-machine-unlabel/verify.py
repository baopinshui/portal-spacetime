from pathlib import Path
from PIL import Image
import numpy as np
d=Path('tmp/time-machine-unlabel');s=Path('tmp/time-machine-pass')
def read(f):return np.array(Image.open(f).convert('RGB')).astype('int16')
for n in (800,930,1184,1350):
 f='f%04d.jpg'%n
 delta=np.abs(read(s/'delivery'/f)-read(d/'delivery'/f))
 boxes=[(400,585),(1382,1572)]
 means=[delta[62:144,a:b].mean() for a,b in boxes]
 for a,b in boxes:delta[48:160,a-16:b+16]=0
 print(n,means,delta.mean());assert min(means)>2 and delta.mean()<1
