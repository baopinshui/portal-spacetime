import av,numpy as np
from pathlib import Path
from PIL import Image
d=Path('tmp/desk-fixboost');p=Path('剪辑/视频/第一节_四条性质_三维网格与操纵器.mp4')
c=av.open(str(p));s=c.streams.video[0];assert (s.frames,s.width,s.height,s.average_rate)==(2901,1920,1080,60)
o=Image.new('RGB',(1080,202))
for j,n in enumerate([2300,2380,2500]):
 c.seek(int(n/60/s.time_base),stream=s);f=next(f for f in c.decode(s) if round(f.time*60)>=n)
 assert round(f.time*60)==n
 im=f.to_image();o.paste(im.crop((590,305,1350,731)).resize((360,202)),(j*360,0))
o.save(d/'操纵器预览.jpg',quality=95)
