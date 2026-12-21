from pathlib import Path
import json,subprocess,cv2,imageio_ffmpeg
import numpy as np
from PIL import Image
w=Path(__file__).resolve().parent;count=477
frames=sorted((w/'native').glob('f*.png'));assert len(frames)==count
def rgb(p):return np.array(Image.open(p).convert('RGB'))
previous=rgb(w.parent/'chapter-seven-half-orbit/native/f0355.png')
assert np.abs(rgb(frames[0]).astype(float)-previous).mean()<.02
# Sample all three exposed faces once the continuum has filled the cube.
im=rgb(frames[-1]);blue=(im[:,:,0]<4)&(im[:,:,1]<4)&(im[:,:,2]>90)
assert blue.sum()>130000
ys,xs=np.where(blue);print('final blue area and bounds',blue.sum(),(xs.min(),ys.min(),xs.max(),ys.max()),flush=True)
s=json.loads((w/'states.json').read_text('utf8'));assert all(np.allclose(x['objects'][-1]['position'],[3,0,0]) for x in s[9:])
assert sorted(set(int(x['dust'][0]+1) for x in s))==[3,5,9,17,33,65,129]
name='第七节_蓝色质点阵逐级加密为尘埃方块.mp4';dest=w.parents[1]/'剪辑/视频'/name
assert not dest.exists()
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-framerate','60','-start_number','0','-i',str(w/'native/f%04d.png'),'-frames:v',str(count),'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-an','-c:v','libx264','-threads','8','-preset','fast','-crf','14','-g','100','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/name)],check=True)
cap=cv2.VideoCapture(str(w/name));assert [cap.get(n) for n in [3,4,5,7]]==[1920,1080,60,count];cap.release();(w/name).rename(dest)
