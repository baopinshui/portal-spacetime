from pathlib import Path
import time,os
from PIL import Image
import numpy as np
w=Path('tmp/rim-video-repair')
while not (w/'time-machine-unlabel--761-1379.done').exists():time.sleep(2)
for k in [800,930,1100,1350]:
 f=f'f{k:04}.jpg';ref=np.array(Image.open(Path('tmp/time-machine-screen-stability/part0')/f),dtype=float)
 new=np.array(Image.open(w/'frames/time-machine-unlabel/delivery'/f),dtype=float)
 d=abs(new-ref)[60:144];score=max(d[:,400:590].mean(),d[:,1382:1572].mean())
 print(k,score,flush=True);assert score<1.5
for k in range(761,1380):
 f=f'f{k:04}.jpg';src=w/'frames/time-machine-unlabel/delivery'/f;t=w/'frames/time-machine-pass/delivery'/f
 tmp=t.with_suffix('.merged');os.link(src,tmp);os.replace(tmp,t)
(w/'labels-verified.ok').write_text('16:9 split with the accepted label-free revision')
