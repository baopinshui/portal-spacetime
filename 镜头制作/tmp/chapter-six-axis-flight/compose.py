from pathlib import Path
from PIL import Image,ImageDraw
import os,sys,math
w=Path(__file__).resolve().parent;cache=w/'cache'
def ease(k,a,b):
 u=min(1,max(0,(k-a)/(b-a)));return u**3*(10+u*(-15+6*u))
def edge(k):return math.floor((960*ease(k,0,71) if k<=462 else 960+960*ease(k,462,534))+.5)
def make(k):
 f=f'f{k:04d}.jpg';out=cache/'delivery'/f
 if out.exists():return
 if k>=534:
  os.link(cache/'full'/f,out);return
 x=edge(k)
 if not x:os.link(cache/'desk'/f,out);return
 with Image.open(cache/'desk'/f) as desk, Image.open(cache/'full'/f) as gate:
  im=Image.new('RGB',(1920,1080))
  if k<=462:
   sx=1440-x;deskStart=x-math.floor(x/2+.5)
  else:
   sx=(1920-x)//2;deskStart=480
  im.paste(gate.crop((sx,0,sx+x,1080)),(0,0))
  im.paste(desk.crop((deskStart,0,deskStart+1920-x,1080)),(x,0))
  if x<1920:ImageDraw.Draw(im).rectangle((x-2,0,x+1,1079),fill='#f5f5f0')
  im.save(out,quality=98,subsampling=0)
if __name__=='__main__':
 (cache/'delivery').mkdir(exist_ok=True)
 for k in range(int(sys.argv[1]),int(sys.argv[2])):make(k)
