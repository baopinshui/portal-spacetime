from pathlib import Path
from PIL import Image,ImageDraw
import json
d=Path('tmp/seam-audit')
flags=json.loads((d/'flags.json').read_text(encoding='utf8'));o=Image.new('RGB',(1050,570));g=ImageDraw.Draw(o)
for i,n in enumerate([630,326,4230,7680,8635,11505]):
 ll=next(v for v in flags.values() if v[1]==n);x,y,w,h=ll[2];im=Image.open(d/'timeline'/f'p{n}.png');cx,cy=x+w//2,y+h//2;cx=max(175,min(1745,cx));cy=max(125,min(955,cy))
 o.paste(im.crop((cx-175,cy-125,cx+175,cy+125)),(350*(i%3),285*(i//3)));g.text((350*(i%3)+3,285*(i//3)+250),str(n))
o.save(d/'candidates.jpg',quality=97)
