from pathlib import Path
from scipy.spatial.distance import cdist
import numpy as np, base64
p=Path(__file__).resolve().parent
lookup=np.frombuffer(base64.b64decode((p/'positions.b64').read_text()),np.float32).reshape(-1,121,6)
phaseCount=len(lookup)
worst=1; floor=1; lowdist=1; rodmin=1; minlen=10;maxlen=0
for k in range(699):
 phase=k/698*phaseCount; j=int(phase);u=phase-j
 a,b,c,d=[lookup[(j+h)%phaseCount] for h in (-1,0,1,2)]
 rows=b+u*.5*((c-a)+u*((2*a-5*b+4*c-d)+u*(3*(b-c)+d-a)))
 C,W=rows[:,:3],rows[:,3:]
 tang=np.gradient(C,axis=0);tang[[0,-1]]=[0,0,-1];tang/=np.linalg.norm(tang,axis=1)[:,None]
 norm=np.cross(tang,W);norm/=np.linalg.norm(norm,axis=1)[:,None]; W=np.cross(norm,tang)
 assert np.allclose(C[0],[0,0,2.7-.56]) and np.allclose(C[-1],[0,0,.056])
 assert np.allclose(W[-1],[0,1,0],atol=3e-5)
 th=k/698*4*np.pi+.25; assert np.allclose(W[0],[np.cos(th),np.sin(th),0],atol=1e-4)
 P=(C[:,None,None,:]+.195*np.linspace(-1,1,11)[None,:,None,None]*W[:,None,None,:]+.010*np.array([-1,1])[None,None,:,None]*norm[:,None,None,:])
 floor=min(floor,P[...,2].min());xyz=P-np.array([0,0,2.7])
 x=xyz[...,0]*np.cos(th)+xyz[...,1]*np.sin(th);y=-xyz[...,0]*np.sin(th)+xyz[...,1]*np.cos(th)
 dist=np.maximum.reduce([abs(x),abs(y),abs(xyz[...,2])])-.56
 if dist.min()<worst: culprit=(k,np.unravel_index(dist.argmin(),dist.shape),C[np.unravel_index(dist.argmin(),dist.shape)[0]])
 worst=min(worst,dist.min());lowdist=min(lowdist,dist[2:].min())
 length=np.linalg.norm(np.diff(C,axis=0),axis=1).sum();minlen=min(minlen,length);maxlen=max(maxlen,length)
 # For non-neighboring radial spans, check lateral clearance on both faces of the band.
 Q=P[:,::2,0,:].reshape(-1,3); ds=cdist(Q,Q); idx=np.repeat(np.arange(121),6)
 ds[abs(idx[:,None]-idx)<10]=np.inf;rodmin=min(rodmin,ds.min())
 assert P.shape==(121,11,2,3)
print('underside and table on one vertical, both endpoint frames verified; cube clearance',worst,'excluding clamp',lowdist,'minimum height',floor,'nonlocal strip separation',rodmin,'arc length',minlen,maxlen)
print(culprit)
assert worst>-.004 and floor>0 and rodmin>.025
