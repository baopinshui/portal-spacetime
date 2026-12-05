import sys,json
import numpy as np,cv2
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
w=Path(__file__).resolve().parent;sys.path.insert(0,str(w))
from encode import items,originals
dest=originals/'门框修复'
times=[(11,35,54),(12,28,2),(13,35,31),(13,55,9),(14,45,42),(15,37,25),(16,42,2),(16,44,18)]
def frame(p,k):
 if p.suffix=='.png':return np.array(Image.open(p).convert('RGB'),dtype='int16')
 cap=cv2.VideoCapture(str(p));cap.set(cv2.CAP_PROP_POS_FRAMES,k);ok,b=cap.read();cap.release()
 if not ok:raise IOError((p,k))
 return b[:,:,::-1].astype('int16')
def png(p):return np.array(Image.open(p).convert('RGB'),dtype='int16')
stats=[]
for m,s,f in times:
 k=(m*60+s)*60+f;entry=next(x for x in items if x['a']<=k<x['b'])
 a=png(w/f'PR-before-{k}.png');b=png(w/f'PR-after-{k}.png')
 ref=frame(originals/entry['name'],k-entry['a']);new=frame(dest/entry['name'],k-entry['a'])
 # Inlaid graphics/subtitles can cover the picture. Measure where the decoded
 # replacement actually differs, above the lower subtitle-safe area.
 delta=(new-ref)[:920];pr=(b-a)[:920];mask=abs(delta).max(axis=2)>22
 v=delta[mask].astype(float);u=pr[mask].astype(float)
 ratio=float((u*v).sum()/max(1,(v*v).sum()))
 stats.append([k,entry['name'],int(mask.sum()),round(ratio,3),int(np.any(pr!=0,axis=2).sum())])
print(stats);(w/'premiere-proof.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),'utf8')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
pic=Image.new('RGB',(948,560),'#22262a');draw=ImageDraw.Draw(pic)
for row,(k,box,label) in enumerate([(41754,(1141,329,1365,435),'11:35:54'),(60122,(670,488,894,594),'16:42:02')]):
 for col,(tag,title) in enumerate([('before','原片'),('after','重渲')]):
  x=16+col*466;y=4+row*278
  draw.text((x,y),label+'　'+title,font=font,fill='white')
  im=Image.open(w/f'PR-{tag}-{k}.png').convert('RGB')
  pic.paste(im.crop(box).resize((448,212),Image.Resampling.NEAREST),(x,y+42))
pic.save(w/'PR门框重渲对照.png')
