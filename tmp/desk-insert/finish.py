from pathlib import Path
import sys,cv2,numpy as np,subprocess,imageio_ffmpeg
d=Path('tmp/desk-insert');cv2.setNumThreads(4);w,h=1920,1080
def pic(p):
 im=cv2.imdecode(np.fromfile(str(p),dtype=np.uint8),1);assert im is not None,p;return im
def smooth(a,b,k):
 t=max(0,min(1,(k-a)/(b-a)));return t*t*(3-2*t)
def mix(a,b,t):return cv2.addWeighted(a,1-t,b,t,0)
v=cv2.VideoCapture('tmp/curv-travel/scene.mp4')
pr=[]
for k in range(530):
 ok,im=v.read();assert ok
 if 89<=k<=174:pr.append(im)
 if k==238:diagram=im
 if k==529:last=im
v.release()
desk=pic('tmp/curv-travel/f0.jpg')
blur=cv2.resize(cv2.GaussianBlur(cv2.resize(desk,(480,270)),(0,0),9),(w,h),interpolation=cv2.INTER_CUBIC)
blur=cv2.convertScaleAbs(blur,alpha=.61,beta=0)
shadowCache={}
def insert(k):
 enter=smooth(0,32,k);leave=smooth(369,410,k);alpha=smooth(5,34,k)*(1-smooth(367,400,k))
 bg=mix(mix(last,blur,smooth(0,17,k)),diagram,smooth(386,410,k))
 if alpha<=0:return bg
 src=pic(d/f'view{11512+k}.png')
 scale=.835+.035*(1-enter)-.012*leave;ww=round(w*scale);hh=round(h*scale);cx=960;cy=509;x=cx-ww//2;y=cy-hh//2
 fg=bg.copy()
 # The border follows the already cropped programme image; include all four source edges.
 key=(ww,hh)
 if key not in shadowCache:
  matte=np.zeros((270,480),np.uint8)
  cv2.rectangle(matte,((x-4)//4,(y+2)//4),((x+ww+4)//4,(y+hh+11)//4),135,-1)
  shadowCache[key]=cv2.GaussianBlur(matte,(0,0),3)
 sh=cv2.resize(shadowCache[key],(w,h),interpolation=cv2.INTER_LINEAR)
 fg=cv2.multiply(fg,cv2.merge([255-sh]*3),scale=1/255)
 cv2.rectangle(fg,(x-3,y-3),(x+ww+2,y+hh+2),(221,222,221),-1)
 fg[y:y+hh,x:x+ww]=cv2.resize(src,(ww,hh),interpolation=cv2.INTER_AREA)
 return mix(bg,fg,alpha)
def paper(k):
 if k<91:
  t=round(85*(1-smooth(0,91,k)));return pr[t]
 return pic(d/f'f{k}.jpg')
def encode(name,n,fn):
 cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','6','-crf','16','-preset','veryfast','-movflags','+faststart',str(d/name)]
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
  for k in range(n):enc.stdin.write(fn(k).tobytes())
  enc.stdin.close();assert enc.wait()==0
if __name__=='__main__':
 if '--sample' in sys.argv:
  pics=[insert(n) for n in [0,18,180,385,410]]+[paper(n) for n in [0,60,91,214,348,415,475,600]]
  o=np.zeros((4*170,4*300,3),np.uint8)
  for i,b in enumerate(pics):o[(i//4)*170:(i//4)*170+169,(i%4)*300:(i%4+1)*300]=cv2.resize(b,(300,169))
  cv2.imencode('.jpg',o)[1].tofile(str(d/'combined.jpg'))
 else:
  encode('insert.mp4',411,insert);encode('paper.mp4',602,paper)

