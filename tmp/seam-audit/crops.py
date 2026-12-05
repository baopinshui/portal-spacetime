from PIL import Image,ImageDraw
from pathlib import Path
d=Path('tmp/seam-audit')
o=Image.new('RGB',(1000,600))
for i,p in enumerate([d/'old0.png',d/'grid/base1177.png',d/'grid/cpu1177.png',d/'grid/d3d1177.png',Path('tmp/desk-soft-rim/sample1944.jpg')]):
 if not p.exists():continue
 im=Image.open(p)
 if i<4:
  tile=im.crop((1435,492,1555,950)).resize((150,560))
  o.paste(tile,(i*157,32));t=im.crop((1260,848,1519,885)).resize((259,74));o.paste(t,(680,(i*110)+32))
 else:o.paste(im.resize((320,180)),(680,420))
 ImageDraw.Draw(o).text((i*157,12),p.name,fill='white')
o.save(d/'grid-test.png')
