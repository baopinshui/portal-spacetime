from pathlib import Path
import numpy as np,json,base64
from scipy.interpolate import BSpline
p=Path(__file__).resolve().parent
ctrl=np.array(json.loads((p/'curves.json').read_text()))
n=120; N=ctrl.shape[1]; samples=801; K=len(ctrl)
knots=np.r_[[0]*4,np.arange(1,N-3)/(N-3),[1]*4];basis=BSpline(knots,np.eye(N),3)
def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
shapes=[];tw=[];walls=[]
exec((p/'fair.py').read_text('utf-8-sig').split('controls=np.array([fit')[0]);
def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
K=len(ctrl);n=120
for i in range(K+1):
 c=ref(i/K*4*np.pi); samples=len(c);ss=np.r_[0,np.linalg.norm(np.diff(c,axis=0),axis=1).cumsum()]
 u=np.interp(np.linspace(0,ss[-1],n+1),ss,np.linspace(0,1,samples)); C=np.stack([np.interp(u,np.linspace(0,1,len(c)),c[:,k]) for k in range(3)],axis=1)
 T=unit(np.gradient(C,axis=0));T[0]=T[-1]=[0,0,-1.];theta=i/K*4*np.pi+.25
 W=[[np.cos(theta),np.sin(theta),0.]]
 for a,b in zip(T[:-1],T[1:]):
  e=np.cross(a,b);v=W[-1]; W.append(unit(v+np.cross(e,v)+np.cross(e,np.cross(e,v))/(1+a@b)))
 W=np.array(W); end=np.array([0,1.,0]);tw.append(np.arctan2(T[-1]@np.cross(W[-1],end),W[-1]@end));shapes.append((C,T,W))
tw=np.unwrap(tw);print('seam twist turns',(tw[-1]-tw[0])/(2*np.pi))


