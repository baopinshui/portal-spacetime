from pathlib import Path
import subprocess as sp, imageio_ffmpeg, cv2, numpy as np
from PIL import Image
r=Path('tmp/stress21')
mov=next(r.rglob('PortalStress.mov'))
out=Path('剪辑/视频/第一节_门面与门框能动张量_静能色标.mp4')
assert not out.exists()
def info(f):
 c=cv2.VideoCapture(str(f))
 v=tuple(round(c.get(i)) for i in (3,4,5,7))
 c.release();return v
print('plate and manim',info(r/'paper-energy.mp4'),info(mov))
assert info(r/'paper-energy.mp4')==(1920,1080,60,1067)
assert info(mov)[:3]==(1920,374,60) and 1067<=info(mov)[3]<=1072
cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-i',str(r/'paper-energy.mp4'),'-i',str(mov),'-filter_complex','[1:v]trim=end_frame=1067,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuva444p[math];[0:v][math]overlay=0:0:format=yuv444,format=yuv420p','-frames:v','1067','-an','-c:v','libx264','-preset','fast','-crf','15','-threads','6','-movflags','+faststart','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',str(r/'master.mp4')]
sp.run(cmd,check=True);assert info(r/'master.mp4')==(1920,1080,60,1067)
cap=cv2.VideoCapture(str(r/'master.mp4'));gallery=Image.new('RGB',(960,810))
for j,k in enumerate((0,178,300,393,520,639)):
 cap.set(cv2.CAP_PROP_POS_FRAMES,k);ok,f=cap.read();assert ok
 gallery.paste(Image.fromarray(cv2.cvtColor(cv2.resize(f,(480,270),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)),((j%2)*480,(j//2)*270))
cap.release();gallery.save(r/'review.jpg',quality=91)
(r/'master.mp4').rename(out)

