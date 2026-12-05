from pathlib import Path
from PIL import Image,ImageDraw
p=Path('tmp/four-clocks');s=Image.new('RGB',(1200,5*244))
for i,k in enumerate([845,2390,2540,2850,2925,2970,3000,3020,3045,3075,3100,3115,3150,3180,3207]):
 x=i%3*400;y=i//3*244;s.paste(Image.open(p/'scout'/f'f{k:04}.jpg').resize((400,225)),(x,y));ImageDraw.Draw(s).text((x+5,y+225),str(k+38329))
s.save(p/'reveal.jpg',quality=94)
