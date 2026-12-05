from PIL import Image,ImageDraw
from pathlib import Path
p=Path('tmp/four-clocks');files=sorted((p/'scout').glob('*.jpg'))
s=Image.new('RGB',(1400,(len(files)+3)//4*217))
for i,f in enumerate(files):
 x=i%4*350;y=i//4*217;s.paste(Image.open(f).resize((350,197)),(x,y));ImageDraw.Draw(s).text((x+5,y+198),str(38329+int(f.stem[1:])))
s.save(p/'overview.jpg',quality=95)
