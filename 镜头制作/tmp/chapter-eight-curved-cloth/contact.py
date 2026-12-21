from pathlib import Path
import sys
from PIL import Image
root=Path(Path('scratch.txt').read_text())
name=sys.argv[1]
ids=sorted((root/name).glob('*.png'),key=lambda x:int(x.stem))
s=Image.new('RGB',(4*400,4*225))
for i,f in enumerate(ids):
 im=Image.open(f).convert('RGB');s.paste(im.resize((400,225)),(i%4*400,i//4*225))
 if int(f.stem) in (269,401,763):im.save(f'{name}-{f.stem}.jpg',quality=97)
s.save(name+'.jpg',quality=96)
