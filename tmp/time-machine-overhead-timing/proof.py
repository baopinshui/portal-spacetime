from pathlib import Path
import subprocess,json,gzip,xml.etree.ElementTree as ET
from PIL import Image
import numpy as np
d=Path('tmp/time-machine-overhead-timing');av=Path('D:/Flowframes/FlowframesData/pkgs/av')
paths=[Path('剪辑/视频')/('第四节_时间机器_'+title+'.mp4') for title in ('升格上方停留','快速归位接续')]
out=d/'上方慢动作与过顶归位.mp4'
subprocess.run([str(av/'ffmpeg.exe'),'-v','error','-n','-i',str(paths[0]),'-i',str(paths[1]),'-filter_complex','[0:v]trim=start_frame=1708,setpts=PTS-STARTPTS,scale=960:540[a];[1:v]trim=end_frame=146,setpts=PTS-STARTPTS,scale=960:540[b];[a][b]concat=n=2:v=1:a=0[v]','-map','[v]','-an','-c:v','libx264','-preset','fast','-crf','17','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(out)],check=True)
stream=json.loads(subprocess.check_output([str(av/'ffprobe.exe'),'-v','error','-show_entries','stream=nb_frames,r_frame_rate','-of','json',str(out)]))['streams'][0];assert stream['nb_frames']=='645' and stream['r_frame_rate']=='60/1'
for i,k in enumerate([1874,1939,2110,2255]):
 ar=[np.asarray(Image.open(p).convert('RGB').resize((480,270)),dtype=float)[15:195,95:445] for p in [d/f'cue{i}.png',d/'delivery'/f'f{k:04}.jpg']]
 cc=np.corrcoef(ar[0].ravel(),ar[1].ravel())[0,1];print('timeline frame',53452+k,cc);assert cc>.97
root=ET.fromstring(gzip.open('剪辑/传送门.prproj','rb').read())
for p in paths:assert str(p.resolve()) in {n.text for n in root.iter('ActualMediaFilePath')}
