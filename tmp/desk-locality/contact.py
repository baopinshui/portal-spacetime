from pathlib import Path
from PIL import Image,ImageDraw
d=Path('tmp/desk-locality'); files=sorted(d.glob('sample*.jpg'),key=lambda p:int(p.stem[6:]));o=Image.new('RGB',(1400,177*((len(files)+4)//5)));draw=ImageDraw.Draw(o)
for i,p in enumerate(files):
 x=i%5*280;y=i//5*177;o.paste(Image.open(p).resize((280,157)),(x,y));draw.text((x+3,y+157),p.stem[6:],fill='white')
o.save(d/'check.jpg',quality=94)

