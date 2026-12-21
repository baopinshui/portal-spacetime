import subprocess
import sys
import cv2
import imageio_ffmpeg
from pathlib import Path
w=Path(__file__).resolve().parent
root=w.parents[1]
start=97354
cuts=[(98492,99299,'第六节_薄门的纯法向平动加速_修正求交.mp4')]

a,b,name=cuts[int(sys.argv[1])]
assert (w/'delivery'/f'f{b-start-1:04d}.jpg').is_file()
dest=root/'剪辑/视频'/name
assert not dest.exists()
out=w/name
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60',
                '-start_number',str(a-start),'-i',str(w/'delivery/f%04d.jpg'),'-frames:v',str(b-a),'-an',
                '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
                '-c:v','libx264','-threads','8','-preset','fast','-crf','16','-pix_fmt','yuv420p','-color_range','tv',
                '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(out)],check=True)
cap=cv2.VideoCapture(str(out))
assert [cap.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
cap.release()
out.replace(dest)
