from pathlib import Path
from PIL import Image,ImageDraw
import cv2,numpy as np,json
d=Path('tmp/seam-audit');cv2.setNumThreads(2);ps=sorted((d/'timeline').glob('p*.png'),key=lambda p:int(p.stem[1:]))
rows=[l.split('|',3) for l in (d/'items.txt').read_text(encoding='utf-8-sig').splitlines()]
summary=[];flags={}
for i,p in enumerate(ps):
 n=int(p.stem[1:]);img=cv2.imdecode(np.fromfile(p,dtype=np.uint8),cv2.IMREAD_COLOR)
 assert img is not None,p
 if i%48==0:sheet=Image.new('RGB',(1200,((min(48,len(ps)-i)+5)//6)*130));draw=ImageDraw.Draw(sheet)
 x=(i%6)*200;y=(i%48//6)*130
 sheet.paste(Image.fromarray(cv2.resize(img,(200,112),interpolation=cv2.INTER_AREA)[:,:,::-1]),(x,y));draw.text((x+4,y+112),str(n),fill='white')
 if i%48==47 or i==len(ps)-1:sheet.save(d/f'survey{i//48}.jpg',quality=90)
 g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.int16)
 # Mark narrow, low-contrast horizontal and vertical lines on smooth image regions.
 # Exclude the subtitle margin. UI outlines and drawn geometry require visual review.
 top=None
 for vert in [0,1]:
  a=(g[8:948,8:-8].T if vert else g[8:948,8:-8]);l,c,r=a[:-4],a[2:-2],a[4:]
  res=(l+r)/2-c
  mask=((res>=4)&(res<=69)&(abs(l-r)<=8)).astype(np.uint8)
  m=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((1,9),np.uint8))
  m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((1,90),np.uint8))
  contours=cv2.findContours(m,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]
  for co in contours:
   xx,yy,ww,hh=cv2.boundingRect(co)
   if hh>6 or ww<100:continue
   box=(yy+10,xx+8,hh,ww) if vert else (xx+8,yy+10,ww,hh)
   candidate=(ww,n,box)
   if top is None or ww>top[0]:top=candidate
 if top is not None:
  names=[Path(f).name for tr,a,b,f in rows if int(a)<=n<int(b)]
  key=' + '.join(names)
  if key not in flags or top[0]>flags[key][0]:flags[key]=top
(d/'flags.json').write_text(json.dumps(flags,ensure_ascii=False,indent=1),encoding='utf8')
print('review sampled frames:',len(ps),'candidate shots:',len(flags))
selected=sorted(flags.values(),reverse=True)
o=Image.new('RGB',(1200,((len(selected)+3)//4)*184));labels=ImageDraw.Draw(o)
for i,(_,n,(x,y,w,h)) in enumerate(selected):
 im=Image.open(d/'timeline'/f'p{n}.png').convert('RGB');g=ImageDraw.Draw(im);g.rectangle((x-8,y-8,x+w+8,y+h+8),outline='magenta',width=3)
 col=i%4*300;row=i//4*184;o.paste(im.resize((300,169)),(col,row));labels.text((col+3,row+169),str(n))
o.save(d/'flag-sheet.jpg',quality=94)
