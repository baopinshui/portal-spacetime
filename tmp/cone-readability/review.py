from pathlib import Path
from PIL import Image,ImageDraw
d=Path('tmp/cone-readability')
files=sorted((d/'delivery').glob('f*.jpg'))
if len(files)>28:files=[files[i] for i in [0,25,50,75,100,128,152,182,221,251,275,314,368,405,454,540,670,741]]
o=Image.new('RGB',(4*310,((len(files)+3)//4)*195))
for k,p in enumerate(files):
 x=k%4*310;y=k//4*195
 o.paste(Image.open(p).resize((310,174)),(x,y));ImageDraw.Draw(o).text((x+4,y+175),p.stem,fill='white')
o.save(d/'review.jpg')
