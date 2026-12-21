from pathlib import Path
from PIL import Image,ImageDraw
import sys,math
def montage(files,path,s=440,n=3):
 h=round(s*9/16)
 canvas=Image.new('RGB',(n*s,math.ceil(len(files)/n)*(h+19)),(31,31,31))
 d=ImageDraw.Draw(canvas)
 for i,f in enumerate(files):
  x,y=i%n*s,i//n*(h+19);im=Image.open(f).convert('RGB')
  im.thumbnail((s,h));canvas.paste(im,(x,y))
  d.text((x+4,y+h+2),str(Path(f).stem)[-28:],fill='white')
 canvas.save(path,quality=93)
if __name__=='__main__':montage(sys.argv[2:],sys.argv[1])