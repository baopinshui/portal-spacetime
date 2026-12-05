from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np, json
from scipy.interpolate import BSpline
from scipy.optimize import least_squares
from scipy.linalg import null_space
p=Path(__file__).resolve().parent
N=11; M=65; phases=96; u=np.linspace(0,1,M); zc=2.70; half=.56; width=.39
knots=np.r_[[0]*4,np.arange(1,N-3)/(N-3),[1]*4]
basis=BSpline(knots,np.eye(N),3)
B=basis(u); free=np.arange(2,N-2); H=B[:,free]
K=basis.derivative(2)(u)[:,free]
def smooth(v):
 v=np.clip(v,0,1);return v**3*(10+v*(-15+6*v))
def unit(x):return x/np.linalg.norm(x)
zr=np.array([0,0,zc]); anchor=np.array([0.,0.,.056]); ray=anchor-zr
radius=np.linspace(half,np.linalg.norm(ray),251)
tilt=np.pi*smooth((radius-.72)/.87)
roll=np.pi*(1-smooth((radius-1.05)/1.30))
def ref(a):
 f=.05+a/2;axis=np.array([np.cos(f),np.sin(f),0.])
 v=np.stack((np.sin(tilt),np.zeros(len(radius)),np.cos(tilt)),1)*radius[:,None]
 v=v*np.cos(roll[:,None])+np.cross(axis,v)*np.sin(roll[:,None])+(v@axis)[:,None]*axis*(1-np.cos(roll[:,None]))+zr
 ss=np.r_[0,np.linalg.norm(np.diff(v,axis=0),axis=1).cumsum()]
 return np.stack([np.interp(u*ss[-1],ss,v[:,k]) for k in range(3)],axis=1)
wFit=(2.25-1.05*smooth((u-.40)/.45))[:,None]
wBend=(.012+.025*smooth((u-.43)/.48))[:,None]
rot=lambda a:np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
floor=.040
def fit(k,near=None):
 s=4*np.pi*k/phases;guide=ref(s);ctrl=np.zeros((N,3))
 ctrl[0]=zr-[0,0,half];ctrl[1]=ctrl[0]-[0,0,.21];ctrl[-1]=anchor;ctrl[-2]=anchor+[0,0,.23]
 fixed=B@ctrl; fixed_b=basis.derivative(2)(u)@ctrl
 x0=np.linalg.lstsq(H,guide-fixed,rcond=None)[0]
 HF=np.diff(H,axis=0); I=np.eye(3)
 Jfit=np.kron(wFit*H,I); Jbend=np.kron(wBend*K,I)
 # Protect the cube using a circumsphere outside the short vertical attachment.
 rmin=.56+.38*smooth(u/.13)
 side=guide-zr; side=side/np.linalg.norm(side,axis=1)[:,None]
 D=basis.derivative(1)(u); Hd=D[:,free]
 minrate=np.minimum(1.0,np.linalg.norm(np.gradient(guide,axis=0),axis=1)*(M-1))*.30
 def calc(x,jac=False):
  c=fixed+H@x.reshape(-1,3)
  rad=c-zr; dist=(rad*side).sum(axis=1); d=np.diff(c,axis=0);ds=np.linalg.norm(d,axis=1); L=ds.sum()
  proj=((D@ctrl+Hd@x.reshape(-1,3))*side).sum(axis=1)
  if not jac:
   return np.r_[((c-guide)*wFit).ravel(),((fixed_b+K@x.reshape(-1,3))*wBend).ravel(),(L-7.12)*75,np.minimum(0,dist-rmin)*45,np.minimum(0,c[:,2]-floor)*40, np.minimum(0,proj-minrate)*13, (4.0*(x-near)).ravel() if near is not None else []]
  jc=(H[:,:,None]*(side)[:,None,:])*(45*(dist<rmin))[:,None,None]
  jz=np.zeros((M,len(free),3));jz[:,:,2]=40*H*(c[:,2]<floor)[:,None]
  return np.vstack([Jfit,Jbend,(75*HF.T@(d/ds[:,None])).ravel(),jc.reshape(M,-1),jz.reshape(M,-1),(13*Hd[:,:,None]*side[:,None,:]*(proj<minrate)[:,None,None]).reshape(M,-1)]+([4*np.eye(len(x))] if near is not None else []))
 result=least_squares(calc,(x0.ravel() if near is None else near),jac=lambda x:calc(x,True),max_nfev=90,ftol=2e-7)
 ctrl[free]=result.x.reshape(-1,3)
 return ctrl
controls=np.array([fit(k) for k in range(phases)])
for iteration in range(14):
 from scipy.ndimage import gaussian_filter1d
 neighbors=gaussian_filter1d(controls,2.2,axis=0,mode='wrap')
 controls=np.array([fit(k,near=neighbors[k,free].ravel()) for k in range(phases)])
(p/'curves.json').write_text(json.dumps(np.round(controls,8).tolist(),separators=(',',':')))
dense=basis(np.linspace(0,1,301)); curves=dense@controls
length=np.linalg.norm(np.diff(curves,axis=1),axis=2).sum(axis=1)
print('length range',length.min(),length.max(),'repeat step',np.max(np.linalg.norm(controls-np.roll(controls,1,axis=0),axis=-1)),flush=True)
