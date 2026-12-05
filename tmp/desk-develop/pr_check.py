from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
d=Path('tmp/desk-develop')
frames=[8073,8074,9197,9198,9364,9554,9649,9749,9850,10018]
out=Image.new('RGB',(1000,5*159))
for j,n in enumerate(frames):
 p=d/f'pr{n}.png'
 im=Image.open(p).convert('RGB')
 if n>=8074 and (d/f'sample{n-8074}.jpg').exists():
  sample=Image.open(d/f'sample{n-8074}.jpg').convert('RGB')
  x=np.array(im.resize((192,108)),dtype='float32')[:80];y=np.array(sample.resize((192,108)),dtype='float32')[:80];print('PR correlation',n,round(np.corrcoef(x.ravel(),y.ravel())[0,1],4))
 thumb=im.resize((250,141));x=(j%4)*250;y=(j//4)*159;out.paste(thumb,(x,y));ImageDraw.Draw(out).text((x+4,y+142),f'{n//3600:02}:{(n//60)%60:02}:{n%60:02}',fill='white')
out.crop((0,0,1000,477)).save(d/'pr-check.jpg',quality=93)
