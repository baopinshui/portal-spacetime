from pathlib import Path
import subprocess,json,gzip,xml.etree.ElementTree as ET
from PIL import Image
import numpy as np
d=Path('tmp/time-machine-polish');av=Path('D:/Flowframes/FlowframesData/pkgs/av')
paths=[Path('剪辑/视频')/('第四节_时间机器_'+title+'.mp4') for title in ('左上归位过顶','再次穿门收镜')]
out=d/'两次绕行与左上归位.mp4'
subprocess.run([str(av/'ffmpeg.exe'),'-v','error','-n','-i',str(paths[0]),'-i',str(paths[1]),'-filter_complex','[0:v]trim=start_frame=1897,setpts=PTS-STARTPTS,scale=960:540[a];[1:v]scale=960:540[b];[a][b]concat=n=2:v=1:a=0[v]','-map','[v]','-an','-c:v','libx264','-preset','fast','-crf','17','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(out)],check=True)
stream=json.loads(subprocess.check_output([str(av/'ffprobe.exe'),'-v','error','-show_entries','stream=nb_frames,r_frame_rate','-of','json',str(out)]))['streams'][0];assert stream['nb_frames']=='748' and stream['r_frame_rate']=='60/1'
for i,k in enumerate([155,395,600,687]):
 ar=[np.asarray(Image.open(p).convert('RGB').resize((480,270)),dtype=float)[15:195,95:445] for p in [d/f'cue{i}.png',d/'delivery'/f'f{k:04}.jpg']]
 cc=np.corrcoef(ar[0].ravel(),ar[1].ravel())[0,1];print('timeline frame',55409+k,cc);assert cc>.97
root=ET.fromstring(gzip.open('剪辑/传送门.prproj','rb').read())
for p in paths:assert str(p.resolve()) in {n.text for n in root.iter('ActualMediaFilePath')}
