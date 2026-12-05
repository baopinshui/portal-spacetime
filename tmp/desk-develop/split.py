from pathlib import Path
import subprocess, imageio_ffmpeg,cv2
from shutil import copy2
d=Path('tmp/desk-develop')
media=Path('剪辑/视频')
names=['第一节_折纸构造与孔内跟拍_舒缓版.mp4','第一节_半柱面展平与红线.mp4']
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-i',str(d/'combined.mp4'),'-map','0:v:0','-c','copy','-f','segment','-segment_times','18.733333333','-segment_time_delta','0.0083','-reset_timestamps','1','-segment_format_options','movflags=+faststart',str(d/'part%d.mp4')],check=True)
for i,n in enumerate([1124,821]):
 path=d/f'part{i}.mp4'
 cap=cv2.VideoCapture(str(path))
 vals=[int(cap.get(p)) for p in [cv2.CAP_PROP_FRAME_COUNT,cv2.CAP_PROP_FPS,cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT]]
 assert vals==[n,60,1920,1080],vals
 cap.set(cv2.CAP_PROP_POS_FRAMES,n-1);ok,img=cap.read();assert ok;cap.release()
 final=media/names[i]
 assert not final.exists()
 copy2(path,final)
 print(i,vals)
