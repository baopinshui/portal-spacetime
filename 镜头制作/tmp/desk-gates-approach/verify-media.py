from pathlib import Path
import json,subprocess
from fractions import Fraction
import numpy as np
d=Path('tmp/desk-gates-approach')
vid=Path('剪辑/视频')
ff='D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe'
probe=ff.replace('ffmpeg','ffprobe')
def verify(p,n):
 raw=json.loads(subprocess.check_output([probe,'-v','error','-show_packets','-show_streams','-show_entries','stream=width,height,r_frame_rate,time_base,nb_frames:packet=pts,stream_index','-of','json',str(p)]))
 s,=raw['streams'];assert (s['width'],s['height'],s['r_frame_rate'],int(s['nb_frames']))==(1920,1080,'60/1',n),s
 pts=sorted(int(x['pts'])*Fraction(s['time_base'])*60 for x in raw['packets'])
 assert pts==list(range(n)), (n,pts[:4],pts[-4:])
def rgb(p,k):
 return np.frombuffer(subprocess.check_output([ff,'-v','error','-i',str(p),'-vf',f'select=eq(n\\,{k})','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-']),np.uint8).astype(float)
a=vid/'第四节_双门前运镜与持续升格.mp4'
b=vid/'第四节_重提原题_双门慢镜背景与快退.mp4'
verify(a,1263);verify(b,1059)
err=np.abs(rgb(a,1262)-rgb(b,0)).mean()
print('Join difference',err);assert err<3
for k in [461,785,1058]:
 assert np.array_equal(rgb(b,k),rgb(vid/'第四节_重提原题_固定镜头快退.mp4',k)),k
print('Sharp and blurred joins, native cadence and original rewind verified.')
