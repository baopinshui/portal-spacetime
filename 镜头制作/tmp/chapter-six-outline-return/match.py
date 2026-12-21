from pathlib import Path
from PIL import Image, ImageDraw
import cv2,numpy as np,json
w=Path(__file__).resolve().parent;prior=w.parent/'chapter-six-local-choice';F=w.parents[1]/'剪辑/视频'
screen=Image.open(Path.home()/'AppData/Local/Temp/codex-clipboard-440bd8a7-fe2a-4da5-b7ac-15f64fc85e2c.png').convert('RGB');print(screen.size)
sc=np.array(screen)
a=np.array(screen.getpixel((0,0)));files=list((prior/'final-program').glob('pr-*.png'))
def tiny(im):
 return np.asarray(im.resize((734,413),Image.Resampling.LANCZOS),float)
matches=[]
for file in files:
 im=tiny(Image.open(file).convert('RGB'))
 for dy in range(0,5):
  # Ignore previous caption and frame edges
  part=np.vstack([im[120+dy:262+dy,42:331],im[120+dy:262+dy,401:690]])
  tar=np.vstack([sc[120:262,42:331],sc[120:262,401:690]])
  matches.append((abs(tar-part).mean(),file.name,dy))
print(sorted(matches)[:9])
for side,nm,x0 in [('left','第六节_和乐回顾地面仰看B门',37),('right','第六节_和乐回顾三只圆盘钟',397)]:
 vid=cv2.VideoCapture(str(F/(nm+'.mp4')));errs=[];tar=sc[120:264,x0+5:x0+294].astype(float)
 for i in range(490 if side=='left' else 330):
  ok,frame=vid.read()
  if not ok:break
  b=cv2.resize(frame,(299,169),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(float)
  for y in [3,4,5]:
   errs.append((abs(b[y:y+144,5:294]-tar).mean(),i,y))
 errs=sorted(errs);print(side,errs[:5])
 vid.set(1,errs[0][1]);ok,frame=vid.read();vid.release();Image.fromarray(frame[:,:,::-1]).save(w/(side+'.png'))
