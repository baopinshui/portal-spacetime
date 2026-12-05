import sys,cv2,numpy as np
from pathlib import Path
from PIL import Image
d=Path('tmp/desk-locality');v=cv2.VideoCapture(str(d/'locality.mp4'))
assert [round(v.get(k)) for k in (7,5,3,4)]==[963,60,1920,1080]
if len(sys.argv)>1:
 out=Image.new('RGB',(960,270))
 for n in [10019,10250,10570,10830,10981]:
  im=Image.open(d/f'pr{n}.png').convert('RGB')
  v.set(cv2.CAP_PROP_POS_FRAMES,n-10019);ok,src=v.read();assert ok
  roi=lambda t:cv2.resize(t,(240,135),interpolation=cv2.INTER_AREA)[:112].ravel()
  corr=np.corrcoef(roi(src[:,:,::-1]),roi(np.array(im)))[0,1];assert corr>.99,(n,corr)
  if n in [10250,10830]:out.paste(im.resize((480,270),Image.Resampling.LANCZOS),(0 if n==10250 else 480,0))
 out.save(d/'keyframes.jpg',quality=94)
