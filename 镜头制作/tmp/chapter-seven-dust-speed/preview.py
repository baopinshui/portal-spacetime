import subprocess, cv2
import imageio_ffmpeg as ff
from top import w,start,end,layer,state,height
from build import bg
from PIL import Image
import numpy as np
v=w.parents[1]/'剪辑/视频';outfile=w/'环绕方块与出射速度推导预览.mp4';size=(960,540)
it=ff.read_frames(str(v/bg),pix_fmt='rgb24',output_params=['-vf','scale=960:540']);meta=next(it)
h=height//2;srgb=((np.arange(256,dtype='float32')/255)**2.4)
inverse=np.rint(255*(np.arange(32769,dtype='float32')/32768)**(1/2.4)).astype(np.uint8)
cmd=[ff.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','960x540','-framerate','60','-i','pipe:','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','6','-pix_fmt','yuv420p','-crf','16','-preset','fast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(outfile)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
 last=None
 for k,buf in enumerate(it):
  im=np.frombuffer(buf,dtype=np.uint8).reshape(540,960,3).copy();key=state(k)
  if key!=last:
   fg=np.asarray(layer(*key).resize((960,h),Image.Resampling.LANCZOS));a=fg[:,:,3:4].astype('float32')/255;light=srgb[fg[:,:,:3]]*a;remain=1-a;last=key
  linear=srgb[im[:h]]*remain+light
  im[:h]=inverse[np.rint(linear*32768).astype('uint16')];enc.stdin.write(im.tobytes())
 enc.stdin.close();assert enc.wait()==0
assert k+1==end-start
cap=cv2.VideoCapture(str(outfile));assert cap.get(7)==end-start and cap.get(5)==60;cap.release()
