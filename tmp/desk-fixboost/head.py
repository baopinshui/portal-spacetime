import av, subprocess,sys
import numpy as np
from PIL import Image
from pathlib import Path
d=Path('tmp/desk-fixboost'); path=Path('剪辑/视频/第一节_四条性质_薄壳虫洞.mp4')
c=av.open(str(path));enc=subprocess.Popen([sys.argv[1],'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','60','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-threads','6','-crf','15','-pix_fmt','yuv420p',str(d/'head.mp4')],stdin=subprocess.PIPE)
for n,f in enumerate(c.decode(video=0)):
 if n>=23:break
 a=Image.open(d/f'ext{n}.png').convert('RGB');b=f.to_image();u=n/22
 enc.stdin.write(Image.blend(a,b,u*u*(3-2*u)).tobytes())
enc.stdin.close();assert enc.wait()==0
