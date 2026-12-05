from pathlib import Path
from PIL import Image,ImageDraw
p=Path('tmp/chapter-four-clock');files=sorted((p/'scout').glob('*.jpg'))
if files:
 sheet=Image.new('RGB',(1400,((len(files)+3)//4)*218))
 for i,f in enumerate(files):
  x=i%4*350;y=i//4*218;sheet.paste(Image.open(f).resize((350,197)),(x,y));ImageDraw.Draw(sheet).text((x+8,y+198),f.stem)
 sheet.save(p/'scout.jpg',quality=93)
print('samples',len(files))
