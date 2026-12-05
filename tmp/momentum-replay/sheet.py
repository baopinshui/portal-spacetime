from PIL import Image,ImageDraw
from pathlib import Path
p=Path('tmp/momentum-replay');files=sorted((p/'scout').glob('*.jpg'))
sheet=Image.new('RGB',(1200,((len(files)+2)//3)*244))
for i,f in enumerate(files):
 x=i%3*400;y=i//3*244;sheet.paste(Image.open(f).resize((400,225)),(x,y));ImageDraw.Draw(sheet).text((x+12,y+225),f.stem)
sheet.save(p/'scout.jpg',quality=93)
