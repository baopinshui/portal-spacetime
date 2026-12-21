from build import *
import numpy as np
from PIL import Image
for i in (0,302,303,515):
 prframe=np.asarray(Image.open(d/f'pr-{123756+i}.png').convert('RGB'))
 for video in (media/name,d/'MC缩放门_PR预览.mp4'):
  raw=sp.check_output([ff,'-v','error','-ss',str(i/60),'-i',video,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
  frame=np.frombuffer(raw,'u1').reshape(1080,1920,3)
  err=frame.astype('i2')-prframe
  for crop in (np.s_[190:830,150:1306],np.s_[250:900,1340:1730],np.s_[101:170,150:1260]):
   print(i,video.suffix,prframe[crop].mean((0,1)).round(1),frame[crop].mean((0,1)).round(1),round(np.abs(err[crop]).mean(),2))
 if i==0:print('pr and mp4 samples',[(x,y,prframe[y,x],frame[y,x]) for x,y in [(724,301),(162,303),(695,582),(1423,457),(138,144),(1749,606)]])