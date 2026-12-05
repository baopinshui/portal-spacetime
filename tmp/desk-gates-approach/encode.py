from pathlib import Path
import time, subprocess,sys
d=Path('tmp/desk-gates-approach')
def wait_frame(index):
 file=d/'slow-frames'/f'f{index:04}.jpg'
 while True:
  if file.exists() and file.stat().st_size>2:
   with file.open('rb') as f:
    f.seek(-2,2)
    if f.read()==b'\xff\xd9':return
  time.sleep(1)
ff='D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe'
wait_frame(1262)
subprocess.run([ff,'-v','error','-n','-framerate','60','-i',str(d/'slow-frames/f%04d.jpg'),'-frames:v','1263','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','fast','-crf','15','-threads','6','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','剪辑/视频/第四节_双门前运镜与持续升格.mp4'],check=True)
wait_frame(1518)
for script in ['next-head.py','verify-media.py']:
 subprocess.run([sys.executable,'-X','utf8',str(d/script)],check=True)
