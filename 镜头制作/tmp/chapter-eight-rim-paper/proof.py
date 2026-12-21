from PIL import Image,ImageDraw
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else 'preview')
frames=sorted([int(f.stem) for f in p.glob("*.jpg")])
out=Image.new('RGB',(1440,270*((len(frames)+2)//3)))
for j,k in enumerate(frames):
    im=Image.open(p/f'{k}.jpg').resize((480,270))
    ImageDraw.Draw(im).text((4,5),str(k),fill='white',stroke_width=1,stroke_fill='black')
    out.paste(im,(480*(j%3),270*(j//3)))
out.save('sheet.jpg',quality=95,subsampling=0)
