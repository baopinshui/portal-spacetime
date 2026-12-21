from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import cv2,numpy as np
d=Path('tmp/seam-audit')
def read(q): return cv2.imdecode(np.fromfile(q,dtype=np.uint8),1)
def imgs(n):return [read(d/path/f'p{n}.png') for path in ('timeline','after')]
def vm(im):return cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(float)
for n in [5516,10018]:
 coords=np.load(d/f'line{n}.npz');y,x,s=(coords[t] for t in ['y','x','axis'])
 def deficit(im):
  g=vm(im);return round(np.median((g[y-3*(1-s),x-3*s]+g[y+3*(1-s),x+3*s])/2-g[y,x]),2)
 print(n,'median line deficit before, after',*[deficit(im) for im in imgs(n)])
for n,x,y,w,h,kind in [(5516,445,148,440,458,'grid'),(5516,1000,290,405,470,'grid'),(5516,840,415,160,190,'green'),(5516,1350,590,180,170,'red'),(10018,475,335,940,430,'red'),(10230,563,240,730,505,'colors'),(8635,448,210,455,545,'guide')]:
 def mask(im):
  tile=im[y:y+h,x:x+w];bb,gg,rr=cv2.split(tile.astype(np.int16));vmn=tile.min(axis=2)
  if kind=='grid':return (vmn>173)&((tile.max(axis=2)-vmn)<45)
  if kind=='green':return (gg>140)&(gg-rr>90)&(gg-bb>85)
  if kind=='red':return (rr>130)&(rr-gg>65)&(rr-bb>65)
  if kind=='guide':
   gr=cv2.cvtColor(tile,cv2.COLOR_BGR2GRAY);sm=cv2.GaussianBlur(gr,(0,0),2);return (sm.astype(float)-gr>3)&(gr>80)
  return (tile.max(axis=2)-vmn>70)&(vmn<137)
 a,b=[mask(im) for im in imgs(n)]
 normal=cv2.dilate(b.astype('uint8'),np.ones((3,3),np.uint8)).astype(bool)
 print(n,kind,int(a.sum()),'retained',round(np.mean(normal[a]),4))
# Same magnification of the before/after Premiere frames. Crops include the physical edges for orientation.
cn=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',23);sm=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
out=Image.new('RGB',(1040,808),(23,26,29));draw=ImageDraw.Draw(out)
for j,t in enumerate(['修正前','修正后']):draw.text((25+j*510,14),t,font=cn,fill='white')
for i,(n,title,box) in enumerate([(5516,'01:31:56　右侧网格下方',(1200,793,1535,918)),(8635,'02:23:55　纸面与孔壁的接边',(490,673,825,798)),(10018,'02:46:58　展平纸带的中部',(795,425,1130,550))]):
 base=56+250*i;draw.text((25,base),title,font=sm,fill=(190,207,213))
 for j,im in enumerate(imgs(n)):
  tile=Image.fromarray(im[:,:,::-1]).crop(box).resize((495,185),Image.Resampling.NEAREST)
  out.paste(tile,(22+510*j,base+36))
out.save(d/'接缝修复对照.png')
