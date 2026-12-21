from pathlib import Path
import json,gzip,xml.etree.ElementTree as ET,subprocess
from PIL import Image
import numpy as np
d=Path('tmp/time-machine-steady-window');av=Path('D:/Flowframes/FlowframesData/pkgs/av')
names=['侧后归位柔和减速','侧后收尾连续减速']
p=[Path('剪辑/视频')/('第四节_时间机器_'+name+'.mp4') for name in names]
out=d/'归位末段预览.mp4'
subprocess.run([str(av/'ffmpeg.exe'),'-v','error','-n','-i',str(p[0]),'-i',str(p[1]),'-filter_complex','[0:v]trim=start_frame=2070,setpts=PTS-STARTPTS,scale=960:540[a];[1:v]trim=end_frame=88,setpts=PTS-STARTPTS,scale=960:540[b];[a][b]concat=n=2:v=1:a=0[v]','-map','[v]','-an','-c:v','libx264','-preset','fast','-crf','16','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(out)],check=True)
for i,k in enumerate([2193,2206,2207,2224]):
 ar=[np.asarray(Image.open(f).convert('RGB').resize((480,270)),dtype=float)[20:195,95:445] for f in [d/f'cue{i}.png',d/'delivery'/f'f{k:04}.jpg']]
 cc=np.corrcoef(ar[0].ravel(),ar[1].ravel())[0,1];print('Premiere',k,cc);assert cc>.99
paths=[n.text for n in ET.fromstring(gzip.open('剪辑/传送门.prproj','rb').read()).iter('ActualMediaFilePath')]
assert all(str(f.resolve()) in paths for f in p)
