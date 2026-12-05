from PIL import Image,ImageDraw
from pathlib import Path
r=Path('tmp/chapter-two');s=Image.new('RGB',(1000,4*204));d=ImageDraw.Draw(s)
for i,p in enumerate(sorted(r.glob('sample*.jpg'))):
 s.paste(Image.open(p).resize((332,186),Image.Resampling.LANCZOS),(i%3*333,i//3*204));d.text((i%3*333,i//3*204+186),p.stem,fill='white')
s.save(r/'sheet.jpg',quality=94)
