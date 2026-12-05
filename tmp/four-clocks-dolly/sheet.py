from pathlib import Path
from PIL import Image,ImageDraw
p=Path('tmp/four-clocks-dolly')
files=sorted((p/'scout').glob('f*.jpg'))
sheet=Image.new('RGB',(1000,((len(files)+3)//4)*155))
for i,f in enumerate(files):
 x=i%4*250;y=i//4*155
 sheet.paste(Image.open(f).resize((250,140)),(x,y));ImageDraw.Draw(sheet).text((x,y+141),str(int(f.stem[1:])+38329))
sheet.save(p/'scout.jpg',quality=90)
