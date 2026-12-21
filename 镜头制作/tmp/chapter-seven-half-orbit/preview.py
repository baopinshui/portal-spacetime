from pathlib import Path
import subprocess,json,imageio_ffmpeg,cv2
w=Path(__file__).resolve().parent;v=w.parents[1]/'剪辑/视频'
cut=json.loads((w/'edits.json').read_text('utf8'))[0]
ff=imageio_ffmpeg.get_ffmpeg_exe()
out=w/'含前镜的半圈环绕预览.mp4'
subprocess.run([ff,'-hide_banner','-loglevel','error','-y','-i',str(v/'第七节_飞远后回望门面_棱锥碎屑.mp4'),'-i',str(v/cut[3]),'-filter_complex','[0:v]trim=start_frame=156:end_frame=204,setpts=PTS-STARTPTS,scale=960:540[a];[1:v]setpts=PTS-STARTPTS,scale=960:540[b];[a][b]concat=n=2:v=1:a=0[out]','-map','[out]','-r','60','-fps_mode','cfr','-an','-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
cap=cv2.VideoCapture(str(out));assert cap.get(7)==404 and cap.get(5)==60;cap.release()

