from PIL import Image,ImageDraw
from pathlib import Path
d=Path('tmp/bound-fractal');im=Image.new('RGB',(6*160,6*188));dr=ImageDraw.Draw(im)
for i in range(36):
 x=i%6*160;y=i//6*188;im.paste(Image.open(d/'scout'/f'f{i:04d}.jpg').resize((160,169)),(x,y));dr.text((x+5,y+169),str(i))
im.save(d/'scout.jpg')
