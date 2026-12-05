from pathlib import Path
from PIL import Image,ImageDraw
w=Path(__file__).resolve().parent
fs=sorted((w/'scout').glob('f*.jpg'))
im=Image.new('RGB',(1120,((len(fs)+3)//4)*176))
for i,f in enumerate(fs):
 x=i%4*280;y=i//4*176;im.paste(Image.open(f).resize((280,157)),(x,y));ImageDraw.Draw(im).text((x+3,y+157),f.stem,fill='white')
im.save(w/'scout.jpg')
