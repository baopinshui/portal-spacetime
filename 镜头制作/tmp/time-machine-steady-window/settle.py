import numpy as np,json
from pathlib import Path
from scipy.spatial.transform import Rotation as R
from scipy.interpolate import BPoly,PchipInterpolator,CubicSpline
d=Path('tmp/time-machine-steady-window')
p=json.loads((d/'old.json').read_text());a=np.array([v['axes'] for v in p]);w=R.from_matrix(a[:-1]@a[1:].transpose(0,2,1)).magnitude()*180/np.pi
f=np.array([v['fov'] for v in p]);x=np.array([v['eye'] for v in p]);v=np.array([v['speed'] for v in p]);metric=np.sqrt(w*w+(15*np.linalg.norm(np.diff(x,axis=0),axis=1))**2+np.diff(f)**2+(25*np.linalg.norm(np.diff(v,axis=0),axis=1))**2)
oldS=np.r_[0,np.cumsum(metric)];F=np.arange(len(p))+2050;orig=CubicSpline(F,oldS)
from scipy.sparse import csc_matrix,eye as eye_matrix,vstack
import osqp
begin,end=2090,2238
out=np.arange(begin,end+1);old=metric[begin-2050:end-2050];n=len(old)
I=np.eye(n);D1=np.diff(I,axis=0);D2=np.diff(I,n=2,axis=0);D3=np.diff(I,n=3,axis=0)
A=[];lo=[];hi=[]
def bound(mat,l,h):
 mat=np.atleast_2d(mat);A.append(mat);lo.extend(np.broadcast_to(l,len(mat)));hi.extend(np.broadcast_to(h,len(mat)))
bound(I,old*.15,old.max()+.005)
bound(D1,-max(abs(np.diff(old))),max(abs(np.diff(old))))
bound(D2,-max(abs(np.diff(old,2))),max(abs(np.diff(old,2))))
bound(D1[2138-begin:],-np.inf,0)
for j in [0,1,2,n-1,n-2,n-3]:bound(I[j],old[j],old[j])
cumulative=np.tril(np.ones((n,n)))
bound(cumulative[-1],sum(old),sum(old))
for k,low,high in [(2193,.58,.65),(2207,.28,.39),(2224,.025,.05)]:
 bound(I[k-begin],low,high)
bound(cumulative[2193-begin-1],old[:2193-begin].sum(),old[:2193-begin].sum())
# Keep the tail moving down to the same final frame, limiting timing offsets at the two labelled frames.
bound(cumulative[2224-begin-1],sum(old[:2224-begin]),sum(old[:2224-begin]))
for k in range(2225,end):bound(cumulative[k-begin-1],sum(old[:k-4-begin]),sum(old[:min(end,k+4)-begin]))
H=I+18000*D2.T@D2+25000*D3.T@D3
solver=osqp.OSQP();solver.setup(P=csc_matrix(H),q=-old,A=csc_matrix(np.vstack(A)),l=lo,u=hi,verbose=False,eps_abs=1e-8,eps_rel=1e-9,max_iter=200000,polishing=True,eps_prim_inf=1e-9,eps_dual_inf=1e-9)
result=solver.solve();print(result.info.status);assert result.info.status.startswith('solved')
new=result.x;S=np.r_[0,np.cumsum(new)];ref=np.r_[0,np.cumsum(old)];S[-1]=ref[-1]
print('old/new last',old[-5:],new[-5:],S[-1]-S[-2],np.min(new));assert np.all(np.diff(S)>0)
mapped=PchipInterpolator(ref,out)(S)
def stats(z):return [round(float(np.abs(a).max()),5) for a in (z,np.diff(z),np.diff(z,2))]
print('peak speed, acceleration, jerk',stats(old),stats(new))
print('marked rates',[(k,round(old[k-begin],3),round(new[k-begin],3),round(mapped[k-begin]-k,2)) for k in [2184,2193,2207,2224,2232,2236]])
grid=np.array(json.loads(Path('tmp/time-machine-overhead-timing/timing.json').read_text()))
kt=CubicSpline(np.arange(1830,2334),grid-1957)
(d/'tail.json').write_text(json.dumps({str(i):float(kt(m)) for i,m in zip(out,mapped)}),'utf8')
