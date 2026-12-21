from PIL import Image,ImageDraw
from pathlib import Path
d=Path('tmp/spacelike-camera-time');files=sorted((d/'scout').glob('*.jpg'))
im=Image.new('RGB',(1000,((len(files)+3)//4)*160));c=ImageDraw.Draw(im)
for i,p in enumerate(files):
 x=i%4*250;y=i//4*160;im.paste(Image.open(p).resize((250,141)),(x,y));c.text((x,y+141),p.stem,fill='white')
im.save(d/'proof.jpg')


