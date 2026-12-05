from pathlib import Path
from PIL import Image
import numpy as np, cv2,subprocess as sp,sys
ff=sys.argv[1];d=Path('tmp/desk-fixboost');w,h=1920,1080
def im(n):return np.asarray(Image.open(d/f'tag{n}.png').convert('RGB')).astype(np.float32)
rgb=cv2.GaussianBlur(im(4338)-im(4339),(0,0),8)
rgb[968:]=rgb[967];rgb=np.clip(rgb,-8,8);r,g,b=rgb.transpose(2,0,1);dy=.2126*r+.7152*g+.0722*b
corr=np.concatenate([(dy*219/255).ravel(),cv2.resize((b-dy)*.474,(960,540),interpolation=cv2.INTER_AREA).ravel(),cv2.resize((r-dy)*.558,(960,540),interpolation=cv2.INTER_AREA).ravel()])
data=sp.check_output([ff,'-v','error','-i',str(d/'fixed-head.mp4'),'-f','rawvideo','-pix_fmt','yuv420p','-'])
out=sp.Popen([ff,'-y','-v','error','-f','rawvideo','-pix_fmt','yuv420p','-s','1920x1080','-r','60','-i','pipe:0','-c:v','libx264','-threads','6','-preset','veryfast','-crf','13',str(d/'balanced.mp4')],stdin=sp.PIPE)
for i,a in enumerate(np.frombuffer(data,np.uint8).reshape(23,-1)):
 u=min(1,i/20);out.stdin.write(np.rint(np.clip(a+(1-u*u*(3-2*u))*corr,0,255)).astype(np.uint8).tobytes())
out.stdin.close();assert out.wait()==0
