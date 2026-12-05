from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import time
d=Path('tmp/desk-gates-approach')
out=Image.new('RGB',(1080,3*330),(25,25,25))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
for i,frame in enumerate([47093,47283,48356,48357,48480,48616]):
 ix=[0,2,3,4,6,7][i];file=d/f'cue{ix}.png'
 for _ in range(30):
  if file.exists():break
  time.sleep(.25)
 with Image.open(file) as im: thumb=im.convert('RGB').resize((540,304),Image.Resampling.LANCZOS)
 x=i%2*540;y=i//2*330;out.paste(thumb,(x,y))
 ImageDraw.Draw(out).text((x+12,y+305),f'{frame//3600:02}:{frame//60%60:02}:{frame%60:02}',font=font,fill='white')
out.save(d/'时间线核对.jpg',quality=94)
