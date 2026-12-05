from pathlib import Path
from PIL import Image,ImageDraw
d=Path('tmp/time-machine-direct-return');fs=sorted((d/'scout').glob('*.jpg'));im=Image.new('RGB',(840,((len(fs)+3)//4)*138));dr=ImageDraw.Draw(im)
for i,f in enumerate(fs):
 x=i%4*210;y=i//4*138;im.paste(Image.open(f).resize((210,118)),(x,y));dr.text((x,y+118),f.stem,fill='white')
im.save(d/'scout.jpg')
