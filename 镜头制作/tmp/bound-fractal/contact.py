from PIL import Image,ImageDraw
from pathlib import Path
d=Path('tmp/bound-fractal');im=Image.new('RGB',(1200,4*186));dr=ImageDraw.Draw(im)
for j,n in enumerate([0,18,38,56,78,94,118,152,179,201,232,263,304,365,425,489]):
 x=j%4*300;y=j//4*186;im.paste(Image.open(d/'delivery'/f'f{n:04d}.jpg').resize((300,169)),(x,y));dr.text((x+4,y+169),str(n))
im.save(d/'preview.jpg')
