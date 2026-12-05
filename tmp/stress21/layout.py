from pathlib import Path
import subprocess as sp,io,imageio_ffmpeg
from PIL import Image
import numpy as np
r=Path('tmp/stress21')
scene=Image.open(r/'sample579.jpg').convert('RGBA')
movie=next(r.rglob('PortalStress.mov'))
sheet=Image.new('RGB',(1040,4*100))
for i,k in enumerate([88,152,247,300,397,456,535,656]):
 d=sp.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',str(k/60),'-i',str(movie),'-frames:v','1','-c:v','png','-f','image2pipe','pipe:1'])
 im=Image.open(io.BytesIO(d)).convert('RGBA')
 print(k,im.getchannel('A').getbbox())
 c=scene.copy();c.alpha_composite(im)
 if k==656:c.convert('RGB').resize((960,540),Image.Resampling.LANCZOS).save(r/'final-view.jpg',quality=93)
 crop=c.crop((0,0,1920,360)).resize((520,98),Image.Resampling.LANCZOS)
 sheet.paste(crop,((i%2)*520,(i//2)*100))
sheet.save(r/'math-review.jpg',quality=94)
