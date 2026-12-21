from pathlib import Path
import os,sys,json,numpy as np
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
def trial(pair):
    a,b=map(int,pair.split(','))
    label=f'angle-{a}-{b}'
    dest=root/label
    dest.mkdir(exist_ok=True)
    if not (dest/'impact.json').exists():
        sp.run(['node','solve.cjs',label],cwd=root,stdout=sp.PIPE,stderr=sp.PIPE,check=True,
               env={**os.environ,'ORIGIN_DISTANCE':str(a),'RADIAL_SPEED':str(b)})
    m=json.loads((dest/'impact.json').read_text('utf8'))
    track=np.fromfile(dest/'track.bin','f4').reshape(-1,400,7)
    p=track[::10,:,:3]
    eye=np.linalg.norm(track[:,:,:3]-[0.,0.,1500.],axis=2)
    near=np.argsort(eye.min(0))[:3]
    proj=p[:,:,:2]*1500/np.maximum(3,1500-p[:,:,2:3])
    active=(np.abs(p[:,:,:2])<((1-p[:,:,2:]/1500)*[960,540]+60)).all(2)&(p[:,:,2]<1560)
    hits=active & (np.abs(proj)<[490,360]).all(2)
    reach=np.where(hits)[0].max()/2+8
    i=int(round((m['fired']-8)*20))
    v=(track[i+1:,:,:3]-track[i:-1,:,:3])*1200
    print(label,'contact',m['fired'],'direct',m['direct'],'last',m['last'],'z > 0',np.sum(v[-1,:,2]>0),'closest',np.round(eye.min(0)[near]),'centre clear',reach,'overlap',round(m['maxDepth'],2),'static',np.max(abs(track[:i,:,:3]-track[0,:,:3])),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as ex:list(ex.map(trial,sys.argv[1:]))
