from pathlib import Path
from PIL import Image,ImageDraw
w=Path(__file__).resolve().parent
fs=sorted((w/'cache/scout').glob('f*.jpg'));im=Image.new('RGB',(1280,((len(fs)+3)//4)*198))
for j,f in enumerate(fs):
 x=j%4*320;y=j//4*198;im.paste(Image.open(f).resize((320,180)),(x,y));ImageDraw.Draw(im).text((x+2,y+181),f.stem,fill='white')
im.save(w/'scout.jpg')
