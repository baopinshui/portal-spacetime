from pathlib import Path
import sys
sys.path.insert(0,'tmp/thin-deep-flip')
from qa import diff,load
import numpy as np
d=Path('tmp/bound-fractal')
files=sorted((d/'delivery').glob('f*.jpg'));assert len(files)==490
prev=load('tmp/cone-development/delivery/f0251.jpg')
rec=[]
for n,p in enumerate(files):
 assert p.stem==f'f{n:04d}'
 cur=load(p);assert np.std(cur)>10
 rec.append(max(diff(cur,prev)));prev=cur
print('join,peak:',rec[0],max(rec),np.argmax(rec))

