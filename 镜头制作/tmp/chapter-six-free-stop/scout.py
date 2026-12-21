from PIL import Image,ImageDraw
from pathlib import Path
w=Path(__file__).resolve().parent
fs=sorted((w/'cache/scout').glob('*.jpg'));im=Image.new('RGB',(1120,((len(fs)+3)//4)*176))
for i,f in enumerate(fs):
 x=i%4*280;y=i//4*176;im.paste(Image.open(f).resize((280,157)),(x,y));ImageDraw.Draw(im).text((x,y+157),f.stem,fill='white')
im.save(w/'scout.jpg')
