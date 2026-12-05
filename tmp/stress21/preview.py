from pathlib import Path
import subprocess as sp,imageio_ffmpeg as ff
from PIL import Image
import io
r=Path('tmp/stress21')
mov=next(r.rglob('PortalStress.mov'))
ff=ff.get_ffmpeg_exe();sheet=Image.new('RGB',(660,4*116))
for i,k in enumerate([85,241,300,450]):
 data=sp.check_output([ff,'-loglevel','error','-ss',str(k/60),'-i',str(mov),'-frames:v','1','-c:v','png','-f','image2pipe','pipe:1'])
 im=Image.open(io.BytesIO(data)).convert('RGBA');print(k,im.getchannel('A').getbbox())
 im.thumbnail((660,115));sheet.paste(im,(0,i*116),im)
sheet.save(r/'formulas.jpg')
