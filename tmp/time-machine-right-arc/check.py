from pathlib import Path
import json,numpy as np
d=Path('tmp/time-machine-right-arc')
q=json.loads((d/'delivery/arc.json').read_text('utf8'));assert len(q)==411
xyz=np.array([p['rel'] for p in q]);vel=np.array([p['speed'] for p in q])
assert np.all(xyz[:,0]<1e-9) and np.all(xyz[:,1]>.39)
assert np.allclose(vel[0],[-.7944016477422464,0,.09447762732204895]) and np.allclose(vel[-1],0)
assert -xyz[:,0].max()<1e-6 and np.allclose(xyz[-1],[0,.41,-2.55])
assert np.max(np.linalg.norm(vel,axis=1))<1 and np.min(np.linalg.norm(xyz,axis=1))>1.8
assert np.any((xyz[:,0]<-1.5)&(xyz[:,2]<-1.2)) and np.min(xyz[:,0])<-2.3
print('relative positions (right, up, rear) at sampled frames',[(i,(-xyz[i,0]).round(2),xyz[i,1].round(2),(-xyz[i,2]).round(2)) for i in [0,80,145,195,304]])
