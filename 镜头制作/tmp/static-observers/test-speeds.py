from pathlib import Path
import cv2,numpy as np
from PIL import Image
d=Path('tmp/static-observers');name='第一节_静态观者与三速同时出发.mp4'
c=cv2.VideoCapture(str(Path('剪辑/视频')/name));assert c.isOpened()
def frame(n):
 c.set(1,n);ok,im=c.read();assert ok
 return im
detections=[]
for n in range(140,242,6):
 im=frame(n);b,g,r=im.astype('int16').transpose(2,0,1)
 m=((r-g>64)&(r-b>62)&(r>170)).astype('uint8')
 m[:285]=0;m[735:]=0;m[:,:650]=0;m[:,1150:]=0
 _,_,stats,centers=cv2.connectedComponentsWithStats(m)
 found=[center for stat,center in zip(stats[1:],centers[1:]) if stat[-1]>130]
 assert len(found)==2,(n,found)
 detections.append(sorted(found,key=lambda p:p[0]))
pos=np.asarray(detections);print('dot y excursion and cross xy excursion in pixels',float(np.ptp(pos[:,0,1])),np.ptp(pos[:,1,:],axis=0));assert np.ptp(pos[:,0,1])>40 and np.ptp(pos[:,1,:],axis=0).max()<1.2
proof=Image.new('RGB',(1200,676))
for j,n in enumerate([140,179,264,449]):
 im=Image.fromarray(frame(n)[:,:,::-1]).resize((600,338),Image.Resampling.LANCZOS);proof.paste(im,(600*(j%2),338*(j//2)))
proof.save(d/'上下运动与三速同发.jpg',quality=96)
