from pathlib import Path
from PIL import Image
d=Path(__file__).parent
for a in ['right','left','throw']:
 out=Image.new('RGB',(4*356,4*200))
 for j,k in enumerate([0,6,10,13,15,17,18,19,20,22,24,26,30,35,42,54]):
  im=Image.open(d/f'whip-{a}-{k}.png').resize((356,200), Image.Resampling.LANCZOS)
  out.paste(im,(j%4*356,j//4*200))
 out.save(d/f'check-{a}.png')