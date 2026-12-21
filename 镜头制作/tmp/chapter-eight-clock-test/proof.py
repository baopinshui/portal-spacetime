from pathlib import Path
from PIL import Image,ImageDraw
import sys
d=Path(Path('scratch.txt').read_text())/sys.argv[1]
w=int(sys.argv[2]);h=round(w*9/16)
n=int(sys.argv[3])
lst=[d/('%04d.png'%int(k)) for k in sys.argv[4:]] or sorted(d.glob('*.png'))
sheet=Image.new('RGB',(n*w,((len(lst)+n-1)//n)*(h+16)))
p=ImageDraw.Draw(sheet)
for i,f in enumerate(lst):
 x=i%n*w;y=i//n*(h+16)
 with Image.open(f) as im:sheet.paste(im.resize((w,h)),(x,y))
 p.text((x+4,y+h),f.stem)
sheet.save('proof.jpg',quality=92)

