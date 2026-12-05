from PIL import Image,ImageDraw
from pathlib import Path
d=Path('tmp/cone-development');fs=[0,28,48,68,87,108,129,149,170,192,215,251]
im=Image.new('RGB',(1080,4*218))
for j,n in enumerate(fs):
 x=j%3*360;y=j//3*218
 im.paste(Image.open(d/'delivery'/f'f{n:04d}.jpg').resize((360,202)),(x,y))
 ImageDraw.Draw(im).text((x+4,y+202),str(n))
im.save(d/'preview.jpg')
