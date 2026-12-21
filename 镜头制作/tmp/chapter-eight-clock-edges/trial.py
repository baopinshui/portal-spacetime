from shoot import *
import numpy as np
from PIL import Image
orig=Path(Path('../chapter-eight-clock-normal/scratch.txt').read_text())/'master'
def view():
 board=Image.new('RGB',(1200,3*290))
 for j,k in enumerate(range(597,603)):
  frame=(tmp/'trial' if k<600 else orig)/('%04d.png'%k)
  f=Image.open(frame);x=j%2*600;y=j//2*290
  board.paste(f.crop((350,280,700,570)),(x,y))
  board.paste(f.crop((1260,500,1510,790)),(x+350,y))
 board.save('continuity.png')
if __name__=='__main__':
 keys=[120,395,407,408,409,469,505,597,598,599]
 job('trial',keys,1920,2)
 for _ in range(140):
  if (tmp/'trial/0599.png').is_file():break
  time.sleep(.1)
 view()
 sheet('trial',[120,395,407,409,469,505],416)
