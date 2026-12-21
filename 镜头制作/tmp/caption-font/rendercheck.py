from pathlib import Path
from PIL import Image
import numpy as np
d=Path('tmp/caption-font')
for n in [1040,2810,9786]:
 a=np.array(Image.open(d/f'BEFORE{n}.png').convert('RGB'));b=np.array(Image.open(d/f'AFTER{n}.png').convert('RGB'));y,x=np.where(np.max(abs(a.astype(float)-b),axis=2)>14)
 print(n,len(x),(x.min(),y.min(),x.max(),y.max()) if len(x) else '')
 if n==9786:
  out=Image.new('RGB',(1060,156))
  for i,pix in enumerate([a,b]):
   im=Image.fromarray(pix);out.paste(im.crop((430,970,1490,1048)),(0,i*78))
  out.save(d/'result.png')

