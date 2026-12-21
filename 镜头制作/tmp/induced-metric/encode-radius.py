from pathlib import Path
import imageio_ffmpeg,subprocess,cv2,numpy as np
from PIL import Image
d=Path('tmp/induced-metric')
assert all((d/f'f{k}.jpg').is_file() for k in range(543))
out=Path('剪辑/视频/第一节_柱面与环面的诱导度规_中平面标注.mp4');assert not out.exists()
ff=imageio_ffmpeg.get_ffmpeg_exe()
tmp=d/'movie.mp4'
subprocess.run([ff,'-hide_banner','-loglevel','error','-y','-framerate','60','-i',str(d/'f%d.jpg'),'-frames:v','543','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-crf','15','-preset','veryfast','-threads','6','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(tmp)],check=True)
cap=cv2.VideoCapture(str(tmp));assert [round(cap.get(i)) for i in [3,4,5,7]]==[1920,1080,60,543]
prev=None;changes=[]
while True:
 ok,f=cap.read()
 if not ok:break
 f=cv2.resize(f,(240,135),interpolation=cv2.INTER_AREA).astype(float)
 if prev is not None:changes.append(float(abs(f-prev).mean()))
 prev=f
cap.release();assert len(changes)==542
print('maximum adjacent frame change',round(max(changes),2),'on frame',changes.index(max(changes))+1)
tmp.rename(out)
