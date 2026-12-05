from pathlib import Path
import subprocess,imageio_ffmpeg,sys,cv2
folder,name,count=sys.argv[1],sys.argv[2],int(sys.argv[3])
dst=Path('剪辑/视频')/name
start=int(sys.argv[4])
assert all((Path(folder)/('f%04d.jpg'%i)).exists() for i in range(start,start+count))
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-framerate','60','-start_number',str(start),'-i',str(Path(folder)/'f%04d.jpg'),'-frames:v',str(count),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','6','-preset','veryfast','-crf','15','-movflags','+faststart',str(dst)],check=True)
v=cv2.VideoCapture(str(dst)); spec=[int(v.get(i)) for i in [cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FPS,cv2.CAP_PROP_FRAME_COUNT]]
assert spec==[1920,1080,60,count],spec
print(spec)
