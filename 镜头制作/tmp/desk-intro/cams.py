import json,math,numpy as np
from pathlib import Path
d=Path('tmp/desk-intro')
eye=np.array([0,-13,7.4]);target=np.array([0,1.2,1.5]);centers=np.array([[-2.55,.55,1.98],[2.55,1.65,1.98]]);angles=np.radians([30,-27])
def cam(e,t):return dict(eye=e.tolist(),target=t.tolist())
cams={'desk':cam(eye,target)}
for i in [0,1]:
 a=np.pi+angles[1-i]-angles[i];R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
 warp=lambda p: centers[1-i]+R@(p-centers[i])
 cams['through'+str(i)]=cam(warp(eye),warp(target))
(d/'cams.json').write_text(json.dumps(cams))
