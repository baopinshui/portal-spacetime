from pathlib import Path
from PIL import Image,ImageDraw
p=Path('tmp/inertial-title')
files=sorted((p/'delivery').glob('f*.jpg'))
if len(files)>=311: files=[files[i] for i in [0,20,44,55,60,65,80,105,145,185,205,230,260,295,310]]
im=Image.new('RGB',(960,((len(files)+2)//3)*197));d=ImageDraw.Draw(im)
for j,f in enumerate(files):
 xy=(j%3*320,j//3*197);im.paste(Image.open(f).resize((320,180)),xy);d.text((xy[0]+8,xy[1]+180),f.stem)
im.save(p/'review.jpg')

