from PIL import Image,ImageDraw
from pathlib import Path
import sys
w=Path(__file__).resolve().parent;files=sorted((w/sys.argv[1]).glob('f*.png'));n=len(files);out=Image.new('RGB',(4*286,((n+3)//4)*179));d=ImageDraw.Draw(out)
for j,p in enumerate(files):
 x=j%4*286;y=j//4*179;out.paste(Image.open(p).resize((286,161)),(x,y));d.text((x+6,y+160),p.stem)
out.save(w/'grid.jpg')
