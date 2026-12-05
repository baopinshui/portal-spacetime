from pathlib import Path
import sys,cv2,numpy as np,subprocess,imageio_ffmpeg
d=Path('tmp/seam-audit/band');source=Path('tmp/desk-insert');cv2.setNumThreads(4);w,h=1920,1080
def pic(p):
 im=cv2.imdecode(np.fromfile(str(p),dtype=np.uint8),1);assert im is not None,p;return im
def smooth(a,b,k):
 t=max(0,min(1,(k-a)/(b-a)));return t*t*(3-2*t)
def mix(a,b,t):return cv2.addWeighted(a,1-t,b,t,0)
v=cv2.VideoCapture('tmp/seam-audit/curv/fixed.mp4')
pr=[]
for k in range(530):
 ok,im=v.read();assert ok
 if 89<=k<=174:pr.append(im)
 if k==238:diagram=im
 if k==529:last=im
v.release()
clean=pic(d/'f80.jpg')
def paper(k):
 if k<80:
  return mix(diagram,clean,smooth(12,85,k+5))
 return pic(d/f'f{k}.jpg')
def encode(name,n,fn):
 cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','6','-crf','16','-preset','veryfast','-movflags','+faststart',str(d/name)]
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
  for k in range(n):enc.stdin.write(fn(k).tobytes())
  enc.stdin.close();assert enc.wait()==0
encode('fixed.mp4',602,paper)
