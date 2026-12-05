from pathlib import Path
import numpy as np,json,base64
from scipy.interpolate import BSpline
p=Path(__file__).resolve().parent
ctrl=np.array(json.loads((p/'curves.json').read_text()))
n=120; N=ctrl.shape[1]; samples=801; K=len(ctrl)
knots=np.r_[[0]*4,np.arange(1,N-3)/(N-3),[1]*4];basis=BSpline(knots,np.eye(N),3)
def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
shapes=[];tw=[];walls=[]
for i in range(K+1):
 c=basis(np.linspace(0,1,samples))@ctrl[i%K]; centre=np.array([0,0,2.70])
 rel=c-centre; r=np.linalg.norm(rel,axis=1)
 def cubic(x):
  x=np.clip(x,0,1);return x*x*(3-2*x)
 # A monotone radial displacement gives the turning edges clearance at the cube's corners.
 pad=.34*cubic((r-.56)/.30)*(1-cubic((r-1.36)/1.19))
 c+=rel*(pad/r)[:,None]
 # Both sockets are on the same axis. The lateral excursion can therefore
 # absorb the small length correction without changing either attachment.
 delta=np.diff(c,axis=0); horizontal=(delta[:,:2]**2).sum(axis=1); vertical=delta[:,2]**2
 target_length=9.10; lo,hi=.98,1.20
 for _ in range(28):
  mid=(lo+hi)/2
  if np.sqrt(mid**2*horizontal+vertical).sum()<target_length:lo=mid
  else:hi=mid
 c[:,:2]*=(lo+hi)/2
 ss=np.r_[0,np.linalg.norm(np.diff(c,axis=0),axis=1).cumsum()]; grid=np.linspace(0,ss[-1],n+1)
 C=np.stack([np.interp(grid,ss,c[:,k]) for k in range(3)],axis=1)
 T=unit(np.gradient(C,axis=0));T[0]=T[-1]=[0,0,-1];theta=i/K*4*np.pi+.25
 W=[[np.cos(theta),np.sin(theta),0.]]
 for a,b in zip(T[:-1],T[1:]):
  e=np.cross(a,b);v=W[-1]; W.append(unit(v+np.cross(e,v)+np.cross(e,np.cross(e,v))/(1+a@b)))
 W=np.array(W); end=np.array([0,1.,0]);tw.append(np.arctan2(T[-1]@np.cross(W[-1],end),W[-1]@end));shapes.append((C,T,W))
tw=np.unwrap(tw);print('seam twist turns',(tw[-1]-tw[0])/(2*np.pi))
assert abs(tw[-1]-tw[0])<.05,'Guide must wrap the physical cube'
for i,(C,T,W) in enumerate(shapes[:-1]):
 u=np.linspace(0,1,n+1); a=tw[i]*(u*u*(3-2*u));W=W*np.cos(a[:,None])+np.cross(T,W)*np.sin(a[:,None])
 walls.append(np.c_[C,W])
arr=np.array(walls).astype('<f4')
(p/'positions.b64').write_text(base64.b64encode(arr.tobytes()).decode())
