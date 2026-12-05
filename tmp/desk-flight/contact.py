from pathlib import Path
from PIL import Image,ImageDraw
d=Path('tmp/desk-flight'); files=sorted(d.glob('sample*.jpg'),key=lambda p:int(p.stem[6:]));o=Image.new('RGB',(1250,158*((len(files)+4)//5)));draw=ImageDraw.Draw(o)
for i,p in enumerate(files):
 x=i%5*250;y=i//5*158;o.paste(Image.open(p).resize((250,141)),(x,y));draw.text((x+3,y+141),p.stem[6:],fill='white')
o.save(d/'check.jpg',quality=95)
