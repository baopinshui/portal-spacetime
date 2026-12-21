import numpy as np,cv2,json
from list import p,clips
from PIL import Image,ImageDraw
names=json.loads((p/'candidates.json').read_text('utf8'))
pics={int(f.stem):np.array(Image.open(f).convert('RGB').resize((96,54),Image.Resampling.BILINEAR)).astype(float) for f in (p/'archived').glob('*.png')}
canvas=Image.new('RGB',(700,3*127))
for row,i in enumerate([7,8,9]):
 cap=cv2.VideoCapture(clips[i]['path']);dist=[];base={}
 for k in range(0,600,5):
  cap.set(1,k);ok,b=cap.read()
  if not ok:continue
  b=cv2.resize(b,(96,54),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(float)
  base[k]=b
  for j,z in pics.items():
   dist.append((np.mean(abs(b-z)),j,k))
 cap.release();unique=[]
 for val,j,k in sorted(dist):
  if j in unique:continue
  unique.append(j)
  if len(unique)==1:
   canvas.paste(Image.fromarray(base[k].astype('uint8')).resize((210,118)),(0,row*127))
   canvas.paste(Image.fromarray(pics[j].astype('uint8')).resize((210,118)),(220,row*127))
  print(i,names[j],round(val,2),k)
  if len(unique)>=2:break
canvas.save(p/'original-saved-camera-match.jpg')

