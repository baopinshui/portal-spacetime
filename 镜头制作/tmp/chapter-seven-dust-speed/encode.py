import subprocess,cv2,imageio_ffmpeg
from build import w,start,end,bg
dest=w.parents[1]/'剪辑/视频'/bg;n=end-start
assert not dest.exists() and (w/'native'/f'f{n-1:04d}.png').is_file()
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-framerate','60','-start_number','0','-i',str(w/'native/f%04d.png'),'-frames:v',str(n),'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-an','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-g','120','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/bg)],check=True)
cap=cv2.VideoCapture(str(w/bg));assert [cap.get(k) for k in [3,4,5,7]]==[1920,1080,60,n];cap.release();(w/bg).replace(dest)
