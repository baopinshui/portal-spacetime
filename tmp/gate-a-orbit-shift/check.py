from PIL import Image
import time
from pathlib import Path
d=Path('tmp/gate-a-orbit-shift');s=Image.new('RGB',(1040,3*293))
for i in range(6):
 for attempt in range(60):
  try:
   with Image.open(d/f'cue{i}.png') as im:t=im.convert('RGB').resize((520,293),Image.Resampling.LANCZOS)
   break
  except OSError:time.sleep(.2)
 s.paste(t,((i%2)*520,(i//2)*293))
s.save(d/'时间线预览.jpg',quality=94)
