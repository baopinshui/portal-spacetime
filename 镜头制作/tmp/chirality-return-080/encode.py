from pathlib import Path
import re,sys,os,subprocess,tempfile
import cv2,imageio_ffmpeg
d=Path(__file__).resolve().parent
frames=d/'delivery'
paths=sorted(frames.glob('f*.jpg'))
assert [p.name for p in paths]==[f'f{i:04d}.jpg' for i in range(523)]
target=Path('剪辑/视频/第四节_门的手性切换与右后方共速跟拍.mp4')
assert not target.exists()
enc=imageio_ffmpeg.get_ffmpeg_exe()
with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.staged.mp4',delete=False) as tmp:
 stage=Path(tmp.name)
try:
 subprocess.run([enc,'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number','0','-i',str(frames/'f%04d.jpg'),'-frames:v','523','-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(stage)],check=True)
 cap=cv2.VideoCapture(str(stage));actual=[int(cap.get(tag)) for tag in (cv2.CAP_PROP_FRAME_COUNT,cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FPS)];cap.release()
 assert actual==[523,1920,1080,60],actual
 os.replace(stage,target)
 print('Encoded',target,target.stat().st_size,actual)
finally:
 if stage.exists():stage.unlink()

