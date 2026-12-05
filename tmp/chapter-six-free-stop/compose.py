from pathlib import Path
from PIL import Image, ImageDraw
import os,math,sys
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-six-camera-mark'/'cache/delivery'
out=w/'cache/delivery';out.mkdir(exist_ok=True)
def ease(k,a,b):
 u=min(1,max(0,(k-a)/(b-a)));return u**3*(10+u*(-15+6*u))
def edge(k):
 t=960*ease(k,0,71) if k<462 else 960+960*ease(k,462,534)
 return math.floor(t+.5)
def make(k):
 f=f'f{k:04d}.jpg';dest=out/f
 if dest.exists():return
 full=w/'cache/full'/f
 x=edge(k)
 if k>=534:
  os.link(full,dest);return
 if x==0:
  os.link(prev/f,dest);return
 with Image.open(prev/f) as original:
  if k<=462:
   im=original.copy()
  else:
   im=Image.new('RGB',(1920,1080))
   with Image.open(full) as shot:
    x0=(1920-x)//2
    im.paste(shot.crop((x0,0,x0+x,1080)),(0,0))
   im.paste(original.crop((960,0,960+1920-x,1080)),(x,0))
  if x<1920:ImageDraw.Draw(im).rectangle((x-2,0,x+1,1079),fill='#f5f5f0')
  im.save(dest,quality=98,subsampling=0)
if __name__=='__main__':
 for k in range(int(sys.argv[1]),int(sys.argv[2])):make(k)
