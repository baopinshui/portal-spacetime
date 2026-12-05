from pathlib import Path
from PIL import Image,ImageDraw
r=Path('tmp/hyper-gate');sheet=Image.new('RGB',(1080,4*219))
for i,p in enumerate(sorted(r.glob('sample*.jpg'),key=lambda v:int(v.stem[6:]))):
 sheet.paste(Image.open(p).resize((360,202),Image.Resampling.LANCZOS),(i%3*360,i//3*219));ImageDraw.Draw(sheet).text((i%3*360,i//3*219+202),p.stem,fill='white')
sheet.save(r/'review.jpg',quality=92)
