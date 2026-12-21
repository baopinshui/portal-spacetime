from pathlib import Path
from PIL import Image
import numpy as np,json,subprocess,sys
d=Path('tmp/gate-a-orbit-shift');frames=d/'delivery'
def rgb(path):return np.asarray(Image.open(path).convert('RGB'),dtype=float)
for k in [121,880]:
 delta=np.abs(rgb(frames/f'f{k:04}.jpg')-rgb(Path('tmp/holonomy-paper-move/delivery')/f'f{k:04}.jpg'))
 print('Scene, desk pixel differences',k,delta[:,:955].mean(),delta[:,965:].mean())
 if k==121:assert delta.mean()<1
 else:assert delta[:,:955].mean()>1 and delta[:,965:].mean()<1
for name,n in [('双门分屏滑入_恢复频移',971),('双门与纸面性质对照_频移',608),('A门双钟_频移与连续环绕',403),('A门双钟_持续环绕',768)]:
 p=Path('剪辑/视频')/f'第四节_{name}.mp4'
 obj=json.loads(subprocess.check_output(['D:/Flowframes/FlowframesData/pkgs/av/ffprobe.exe','-v','error','-show_entries','stream=nb_frames,width,height,r_frame_rate','-of','json',str(p)]))
 s,=obj['streams'];assert (int(s['nb_frames']),s['width'],s['height'],s['r_frame_rate'])==(n,1920,1080,'60/1')
for k in [1579,1982,2749]:
 diff=np.abs(rgb(frames/f'f{k:04}.jpg')-rgb(frames/f'f{k-1:04}.jpg')).mean()
 print('Adjacent frame delta',k,diff);assert .015<diff<8
