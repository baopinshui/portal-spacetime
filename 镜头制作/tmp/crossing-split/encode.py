from pathlib import Path
import numpy as np, subprocess,json,cv2
from scipy.interpolate import PchipInterpolator
import imageio_ffmpeg
d=Path(__file__).resolve().parent
out=d/'split.mp4'
keys=[(0,0),(40,3),(125,8),(138,10),(225,14),(299,16.76),(317,17.25),(360,20),(470,30),(504,32.76),(522,33.25),(573,36),(705,46),(720,48),(827,54),(885,3359/60)]
x,y=zip(*keys)
frames=np.rint(PchipInterpolator(x,y)(np.arange(886))*60).astype(int).tolist()
assert len(set(frames))==886 and frames[0]==0 and frames[-1]==3359
def select(v):
 if len(v)==1:return f'eq(n,{v[0]})'
 k=len(v)//2
 return f'if(lt(n,{v[k]}),{select(v[:k])},{select(v[k:])})'
(d/'filter.txt').write_text("select='"+select(frames)+"',settb=1/60,setpts=N,scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=tv:out_range=tv,format=yuv420p",'ascii')
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-i',str(Path.home()/'Downloads'/'portal-film (1).webm'),'-filter_script:v',str(d/'filter.txt'),'-fps_mode','cfr','-r','60','-an','-c:v','libx264','-preset','veryfast','-threads','6','-crf','15','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(out)],check=True)
c=cv2.VideoCapture(str(out));assert [c.get(i) for i in (3,4,5,7)]==[1920,1080,60,886];c.release()
(d/'source-frames.json').write_text(json.dumps(frames))
print('Encoded 886 frames.')
