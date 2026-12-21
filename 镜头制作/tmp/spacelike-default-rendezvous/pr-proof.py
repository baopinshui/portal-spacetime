from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,time
d=Path('tmp/spacelike-default-rendezvous');sheet=Image.new('RGB',(960,360));arr=[]
for i in range(6):
 for _ in range(30):
  try:im=Image.open(d/f'cue{i}.png').convert('RGB');break
  except OSError:time.sleep(.3)
 thumb=im.resize((320,180));sheet.paste(thumb,(320*(i%3),180*(i//3)));arr.append(np.array(im,dtype=float))
print('PR join (upper 84%)',abs(arr[0][:907]-arr[1][:907]).mean())
sheet.save(d/'PR时间线核对.jpg',quality=95)
