from record import *
import numpy as np
from PIL import Image
ref=np.asarray(Image.open('C:/Users/bcy00/AppData/Local/Temp/codex-clipboard-7d691ab3-6915-47bb-9c07-b141a0e96fdc.png').convert('RGB'))
target=ref[100:665:4,20:1100:4]
raw=sp.check_output([ff,'-v','error','-ss','8.6','-i',d/'level3.mp4','-frames:v','160','-vf','crop=1080:568:20:100','-pix_fmt','rgb24','-f','rawvideo','-'])
arr=np.frombuffer(raw,'u1').reshape(-1,568,1080,3)[:,::4,::4,:]
err=np.abs(arr.astype('i2')-target).mean((1,2,3))
for i in np.argsort(err)[:6]:print(i+516,round(err[i],3))
f=int(np.argmin(err))+516
sp.run([ff,'-y','-v','error','-ss',str(f/60),'-i',d/'level3.mp4','-frames:v','1','-update','1',d/'match.png'],check=True)