from pathlib import Path
import sys,cv2,numpy as np,subprocess,imageio_ffmpeg
d=Path('tmp/desk-halves');source=Path('tmp/desk-insert');cv2.setNumThreads(4);w,h=1920,1080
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
# Sample the unobstructed deep-green mat from the previous inset. Use only
# that material behind the video, including its upper border and corners.
approved=cv2.VideoCapture(str(source/'insert.mp4'));approved.set(1,170);ok,plate=approved.read();assert ok;approved.release()
def sample(x,y):
 return np.median(plate[y-15:y+16,x-15:x+16],axis=(0,1))
topLeft,topRight=sample(48,690),sample(1870,690)
bottomLeft,bottomRight=sample(80,1020),sample(1810,1020)
corners=np.array([[topLeft,topRight],[bottomLeft,bottomRight]],dtype=np.float32)
blur=cv2.resize(corners,(w,h),interpolation=cv2.INTER_LINEAR).round().astype(np.uint8)
clean=pic(d/'f80.jpg')
shadowCache={}
def insert(k):
 enter=smooth(0,32,k);leave=smooth(369,410,k);alpha=smooth(5,34,k)*(1-smooth(367,400,k))
 bg=mix(mix(last,blur,smooth(0,17,k)),diagram,smooth(386,410,k))
 if alpha<=0:return bg
 src=pic(source/f'view{11512+k}.png')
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
 if k<80:
  return mix(diagram,clean,smooth(12,85,k+5))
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

