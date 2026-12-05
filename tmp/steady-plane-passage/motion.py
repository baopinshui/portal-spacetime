import json,re
import numpy as np
from pathlib import Path
d=Path('tmp/steady-plane-passage')
def readkeys(folder,name):
 return np.array(json.loads(re.search(r'const '+name+r'=(\[.*?\]);',(folder/'left.js').read_text('utf-8-sig'))[1]))
def poses():
 byframe={}
 for f in ('check-poses.json','poses.json'):
  for p in json.loads((d/'final3'/f).read_text('utf8')):byframe[p['n']]=p
 return [byframe[n] for n in range(503,877)]
p=poses()
eye=np.array([v['eye'] for v in p]);aim=np.array([v['aim'] for v in p])
direction=aim-eye
bearing=np.rad2deg(np.unwrap(np.arctan2(direction[:,1],direction[:,0])))
tilt=np.rad2deg(np.arctan2(direction[:,2],np.linalg.norm(direction[:,:2],axis=1)))
inside=np.array([v['chart']!=0 for v in p])
assert np.ptp(bearing)<1e-6 and np.all(np.diff(tilt)>=-1e-7)
frames=np.where(inside)[0];assert len(frames)>80 and frames[-1]-frames[0]+1==len(frames)
src=readkeys(d,'sourceFrame')
old=readkeys(Path('tmp/rim-light-follow'),'clock')
old=np.interp(np.linspace(0,len(old)-1,374),np.arange(len(old)),old)
prev=((old>=(src[frames[0]-1]+src[frames[0]])/2)&(old<(src[frames[-1]+1]+src[frames[-1]])/2)).sum()
print('fixed bearing',round(bearing[0],3),'degrees; max pitch per frame',round(np.abs(np.diff(tilt)).max(),3),'degrees; throat old/new:',prev,len(frames),'frames; timeline:',22961+frames[0],22961+frames[-1])
