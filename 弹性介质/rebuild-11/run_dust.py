from pathlib import Path
import numpy as np,h5py,json,time
from scipy.integrate import solve_ivp
O=Path(__file__).resolve().parent;L=.3
def metric(q,eps):
 x,y,s=q.T;z=np.clip((s+L)/(2*L),0,1);f=z**3*(10-15*z+6*z*z);df=30*z*z*(1-z)**2/(2*L)
 ac=-.4**2/(3*(1-eps*.4**2));wc=-.4/(3*(1-eps*.4**2));a=ac*f;ad=ac*df;w=wc*f;wd=wc*df
 N=1+eps*a*x;beta=np.column_stack([w*s,0*x,-w*x]);grad=np.column_stack([a,0*x,ad*x]);db=np.zeros((len(q),3,3));db[:,0,2]=wd*s+w;db[:,2,0]=-w;db[:,2,2]=-wd*x
 return N,beta,grad,db
def solve(name):
 wall=time.perf_counter();eps=1 if '_rel_' in name else 1/299792458**2;roll='roll' in name
 grid=np.linspace(-.44,.44,9);z,y,x=np.meshgrid(grid,grid,grid,indexing='ij');A=np.stack([x,y,z],-1).reshape(-1,3)
 ts=np.arange(-3 if roll else -6,60+1e-6 if roll else 48+1e-6,1/30)
 if roll:
  ga=1/np.sqrt(1-eps*.5**2);s=A[None,:,2]/ga-.5*ts[:,None];u=np.clip((s+L)/(2*L),0,1);G=np.where(s>=L,s,np.where(s<=-L,0,2*L*u**4*(2.5-3*u+u*u)))
  theta=.25*(A[None,:,2]/ga-G)/.5;c=np.cos(theta);sn=np.sin(theta)
  Q=np.stack([-c*A[None,:,0]-sn*A[None,:,1],-sn*A[None,:,0]+c*A[None,:,1],s],-1);err=0;method='exact axial-roll worldline template'
 else:
  ga=1/np.sqrt(1-eps*.4**2);om=.4/3;ang=ga*ts[0]*om
  q=np.column_stack([np.cos(ang)*(3+A[:,0])-np.sin(ang)*A[:,2]-3,A[:,1],(-np.sin(ang)*(3+A[:,0])-np.cos(ang)*A[:,2])/ga])
  v=np.column_stack([ga*ga*om*q[:,2],np.zeros(len(A)),-om*(3+q[:,0])]);N,b,_,_=metric(q,eps);p=(v+b)/np.sqrt(N*N-eps*np.sum((v+b)**2,axis=1))[:,None]
  def rhs(t,state):
   q,p=state.reshape(2,-1,3);N,b,g,db=metric(q,eps);e=np.sqrt(1+eps*np.sum(p*p,axis=1));return np.stack([N[:,None]*p/e[:,None]-b,-e[:,None]*g+np.einsum('nji,nj->ni',db,p)]).ravel()
  sol=solve_ivp(rhs,(ts[0],8),np.stack([q,p]).ravel(),method='DOP853',rtol=2e-10,atol=2e-12,max_step=.04,dense_output=True)
  assert sol.success;Y=sol.sol(np.minimum(ts,8)).T.reshape(len(ts),2,-1,3);Q=Y[:,0].copy();P=Y[:,1];Q[ts>8]+=(ts[ts>8,None,None]-8)*P[ts>8]/np.sqrt(1+eps*np.sum(P[ts>8]**2,axis=2))[:,:,None]
  assert Q[-1,:,2].max()<-L
  energies=[]
  for k in range(0,len(ts),30):
   N,b,g,db=metric(Q[k],eps);p=P[k];p2=np.sum(p*p,axis=1);ax=g[:,0]*Q[k,:,0];nu=2*ax+eps*ax*ax
   energies.append((nu+p2+eps*nu*p2)/(N*np.sqrt(1+eps*p2)+1)-np.sum(b*p,axis=1))
  err=float(np.max(np.abs(np.array(energies)-energies[0])));method='DOP853 independent particle Hamilton equations'
 assert np.isfinite(Q).all() and np.abs(Q[:,:,:2]).max()<2
 d=O/'results'/name;d.mkdir(exist_ok=True)
 with h5py.File(d/'simulation.h5','w') as f:
  for k,v in dict(t=ts,q=Q,reference=A).items():f.create_dataset(k,data=v,compression='lzf')
 summary=dict(id=name,metric='common-motion-flat',a=.3,h=.6/np.pi,particles=len(A),method=method,max_specific_energy_drift=err,wall_seconds=time.perf_counter()-wall,complete=True)
 (d/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)
if __name__=='__main__':
 for name in ['dust_rel_flip','dust_si_flip','dust_rel_roll','dust_si_roll']:solve(name)
