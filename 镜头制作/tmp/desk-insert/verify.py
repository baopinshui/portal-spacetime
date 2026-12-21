import cv2,numpy as np
from PIL import Image
from pathlib import Path
d=Path('tmp/desk-insert');ns=[11512,11680,11922,11923,12020,12148,12273,12394,12524]
im=Image.new('RGB',(1080,609))
vs=[cv2.VideoCapture(str(d/f'{s}.mp4')) for s in ['insert','paper']]
for i,n in enumerate(ns):
 j=int(n>=11923);v=vs[j];v.set(1,n-[11512,11923][j]);ok,a=v.read();assert ok
 b=Image.open(d/f'proof{n}.png').convert('RGB')
 down=lambda t:cv2.resize(t,(240,135),interpolation=cv2.INTER_AREA)[:114].ravel()
 cor=np.corrcoef(down(a[:,:,::-1]),down(np.array(b)))[0,1]
 print(n,round(cor,4));assert cor>.99
 im.paste(b.resize((360,202),Image.Resampling.LANCZOS),(i%3*360,i//3*203))
im.save(d/'verified.jpg',quality=94)
