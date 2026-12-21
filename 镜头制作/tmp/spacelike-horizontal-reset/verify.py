from pathlib import Path
from PIL import Image
import numpy as np,time
d=Path('tmp/spacelike-horizontal-reset')
sheet=Image.new('RGB',(960,180))
for i,k in enumerate([189,263,309]):
 for _ in range(60):
  try:t=Image.open(d/f'pr{i}.png').convert('RGB').resize((320,180));break
  except OSError:time.sleep(.25)
 base=Image.open(d/'delivery'/f'f{k:04d}.jpg').convert('RGB').resize((320,180))
 delta=np.abs(np.asarray(t,dtype=float)[:153]-np.asarray(base,dtype=float)[:153]).mean()
 assert delta<5,(k,delta)
 sheet.paste(t,(320*i,0))
sheet.save(d/'PR换场核对.jpg',quality=94)
