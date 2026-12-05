import subprocess as sp,numpy as np,cv2 as cv,sys
from pathlib import Path
ff=sys.argv[1];d=Path('tmp/desk-fixboost')
def raw(path,start,count):
 data=sp.check_output([ff,'-loglevel','error','-ss',str(start/60),'-i',str(path),'-frames:v',str(count),'-pix_fmt','yuv420p','-f','rawvideo','-'])
 return np.frombuffer(data,dtype=np.uint8).reshape(count,1620,1920)
prev=raw(Path('剪辑/视频/第一节_桌面俯视下降至近景.mp4'),714,2).astype(float)
head=raw(d/'head.mp4',0,23);back=raw(d/'母版.mp4',23,1) if (d/'母版.mp4').exists() else None
target=prev[1]+.75*np.clip(prev[1]-prev[0],-15,15)
diff=target-head[0]
frames=[]
for i,arr in enumerate(head):
 u=min(1,i/15);w=1-u*u*(3-2*u)
 frames.append(np.clip(np.rint(arr+w*diff),0,255).astype(np.uint8))
sp.run([ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s','1920x1080','-r','60','-i','pipe:0','-c:v','libx264','-pix_fmt','yuv420p','-crf','13','-threads','6','-preset','veryfast',str(d/'fixed-head.mp4')],input=b''.join(f.tobytes() for f in frames),check=True)
