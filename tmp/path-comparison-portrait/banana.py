from pathlib import Path
import subprocess, math, sys, cv2, numpy as np, imageio_ffmpeg
from PIL import Image,ImageDraw
p=Path(__file__).resolve().parent
ref=Path('D:/类空观者/视频，音频，剪辑')
media=Path('剪辑/视频')
video=media/'第四节_殴打直觉_竖分屏盖香蕉.mp4'
ff=imageio_ffmpeg.get_ffmpeg_exe();cv2.setNumThreads(3)
W,H=1920,1080;N=44715-44463
def load(path):return cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
prior=load('tmp/path-comparison-portrait/delivery/f0650.jpg')
photo=load(ref/'meme.jpg')
# Reconstruct the reference Motion settings in its 1920 by 1080 sequence.
stillScale=2.80
table=cv2.warpAffine(photo,np.float32([[stillScale,0,(W-photo.shape[1]*stillScale)/2],[0,stillScale,(H-photo.shape[0]*stillScale)/2]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
# Conservative bounds around the actual banana in the 720 x 405 reference still.
fruitLo=np.float32([77,119])*stillScale+np.float32([-48,-27])
fruitHi=np.float32([244,387])*stillScale+np.float32([-48,-27])
startQuad=np.float32([[0,0],[W-1,0],[W-1,H-1],[0,H-1]])
landingScale=.448
half=np.float32([H-1,W-1])*landingScale/2
bananaCenter=np.clip((fruitLo+fruitHi)/2,half+12,np.float32([W,H])-12-half)
assert np.all(bananaCenter-half<fruitLo) and np.all(bananaCenter+half>fruitHi)
endQuad=(startQuad-startQuad.mean(axis=0))*landingScale+bananaCenter
def ease(x):
 u=np.clip(x,0,1)
 return u*u*(3-2*u)
def renderSpin(time):
 if time<=0:return prior
 u=min(1,time/.88);ang=(math.tau*2+math.pi/2)*ease(u)
 move=1-(1-u)**2.1
 rect=startQuad*(1-move)+endQuad*move
 center=rect.mean(axis=0)
 rot=np.float32([[math.cos(ang),math.sin(ang)],[-math.sin(ang),math.cos(ang)]])
 quad=np.float32((rect-center)@rot+center)
 transform=cv2.getPerspectiveTransform(startQuad,quad)
 plate=cv2.warpPerspective(prior,transform,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
 matte=np.zeros((H,W),np.uint8)
 cv2.fillConvexPoly(matte,np.rint(quad*16).astype(np.int32),255,cv2.LINE_AA,4)
 base=cv2.convertScaleAbs(table,alpha=min(1,time/.88))
 alpha=matte.astype(np.float32)[:,:,None]/255
 return np.rint(base*(1-alpha)+plate*alpha).astype(np.uint8)
settled=renderSpin(.88)
# Clip on V3 is played for 1.56 s and held at that source time; V4 then fades to black.
sw,sh=round(1280*.74473037719727),round(720*.74473037719727)
x,y=round(.64756258234519293*W-sw/2),round(.42037470725995268*H-sh/2)
cmd=[ff,'-loglevel','error','-i',str(ref/'meme.mp4'),'-an','-vf',f'fps=60,scale={sw}:{sh}:flags=lanczos','-frames:v','95','-pix_fmt','bgr24','-f','rawvideo','pipe:1']
raw=subprocess.check_output(cmd);blast=np.frombuffer(raw,np.uint8).reshape(-1,sh,sw,3)
assert len(blast)==95
def frame(k):
 if k==0:return prior
 t=k/60.
 if t<.88:
  samples=[renderSpin(max(0,t+off/60)) for off in [-.24,0,.24]]
  return cv2.addWeighted(cv2.addWeighted(samples[0],.5,samples[2],.5,0),.5,samples[1],.5,0)
 out=settled.copy()
 if k>=96:
  b=min(k-96,94)
  out[y:y+sh,x:x+sw]=blast[b]
 if k>=218:
  out=cv2.convertScaleAbs(out,alpha=max(0,min(1,(251-k)/33.6)))
 return out
if '--proof' in sys.argv:
 s=Image.new('RGB',(960,4*192))
 for i,k in enumerate([0,10,25,40,55,94,98,121,162,195,230,251]):
  b=frame(k);x0=i%3*320;y0=i//3*192;s.paste(Image.fromarray(b[:,:,::-1]).resize((320,180)),(x0,y0));ImageDraw.Draw(s).text((x0,y0+180),str(k))
 s.save(p/'scout.jpg',quality=91);sys.exit()
cmd=[ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-preset','veryfast','-crf','15','-threads','6','-movflags','+faststart',str(video)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
 for k in range(N):enc.stdin.write(memoryview(frame(k)))
 enc.stdin.close()
 if enc.wait():raise RuntimeError('encode failed')
v=cv2.VideoCapture(str(video));spec=[int(v.get(j)) for j in [3,4,5,7]]
assert spec==[W,H,60,N],spec
print(video,spec)
