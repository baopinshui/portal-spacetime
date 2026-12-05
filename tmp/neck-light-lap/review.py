from pathlib import Path
import json,cv2,imageio_ffmpeg,subprocess
d=Path('tmp/neck-light-lap')
jobs=json.loads((d/'jobs.json').read_text('utf8'))
files=[(Path('剪辑/视频')/(name+'.mp4')).resolve() for a,b,name in jobs]
lst=d/'review.ffconcat'
lst.write_text('ffconcat version 1.0\n'+''.join("file '"+p.as_posix()+"'\n" for p in files),'utf8')
dst=d/'孔边跟光与绕门回望.mp4'
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-f','concat','-safe','0','-i',str(lst),'-c','copy','-movflags','+faststart',str(dst)],check=True)
cap=cv2.VideoCapture(str(dst));assert cap.get(cv2.CAP_PROP_FRAME_COUNT)==sum(b-a for a,b,_ in jobs)
