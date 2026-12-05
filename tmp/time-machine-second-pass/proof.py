from pathlib import Path
from PIL import Image
import time
d=Path('tmp/time-machine-second-pass');im=Image.new('RGB',(960,180))
for i in range(3):
 for j in range(40):
  try: t=Image.open(d/f'cue{i}.png').convert('RGB').resize((320,180));break
  except OSError:time.sleep(.2)
 im.paste(t,(320*i,0))
im.save(d/'时间线.jpg')
