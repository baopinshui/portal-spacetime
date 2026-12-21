from pathlib import Path
import json, subprocess as sp, numpy as np, os
w=Path(__file__).resolve().parent
from correct import ff,info,curve
def image(p,k):
    fmt=info(p)
    raw=sp.check_output([ff,'-v','error','-ss',f'{k/60:.9f}','-i',p,'-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24','-f','rawvideo','-threads','1','-'])
    return np.frombuffer(raw,np.uint8).reshape(int(fmt['height']),int(fmt['width']),3)
def error(a,b):
    return round(float(np.mean(np.abs(a.astype(float)-b))),3)
if __name__=='__main__':
    root=w.parents[1]
    path=root/'剪辑/视频/第七节_顶面拉远后固定双门全景.mp4'
    for tag,ks in [('pull',[0,28,54]),('volume',[155,247,372,609])]:
        for i,k in enumerate(ks):
            old=image(path if tag=='pull' else w.parent/'chapter-seven-flip-limit/scene.mp4',k)
            ref=image(w/('control-'+tag+'.mp4'),i)
            now=image(w/(tag+'.mp4'),k if tag=='pull' else k-155)
            print(tag,k,'replay discrepancy',error(old,ref),'change',error(ref,now),'vs bulk transform',error(curve(ref/255),now),flush=True)
