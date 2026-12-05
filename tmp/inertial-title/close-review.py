from pathlib import Path
from PIL import Image, ImageDraw
p=Path('tmp/inertial-title')
im=Image.new('RGB',(1280,3*196)); d=ImageDraw.Draw(im)
for i,n in enumerate([0,58,64,84,110,135,166,180,204,235,268,310]):
 x=i%4*320;y=i//4*196;im.paste(Image.open(p/'delivery'/f'f{n:04}.jpg').resize((320,180)),(x,y));d.text((x+5,y+180),str(n))
im.save(p/'close-review.jpg')
