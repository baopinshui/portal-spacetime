from pathlib import Path
import numpy as np,h5py,json,time
from scipy.integrate import solve_ivp
O=Path(__file__).resolve().parent;H=O/'highres';L=.3;v=.4;D=3
def solve(name,c,n=128,tol=2e-13,step=.02,tag='production'):
 wall=time.perf_counter();eps=1/c**2;ga=1/np.sqrt(1-eps*v*v);om=v/D
 axis=np.linspace(-.44,.44,n+1);Z,X=np.meshgrid(axis,axis,indexing='ij');X=X.ravel();Z=Z.ravel();t0=-6;angle=ga*t0*om
 x=np.cos(angle)*(D+X)-np.sin(angle)*Z-D;s=(-np.sin(angle)*(D+X)-np.cos(angle)*Z)/ga
 def rhs(t,y):
  x,s,proper=y.reshape(3,-1);z=np.clip((s+L)/(2*L),0,1);f=z**3*(10-15*z+6*z*z)
  # Exact invariant submanifold: px=0, ps=-gamma*v. No projection is used.
  return np.stack([ga*ga*om*f*s,-v-om*f*x,(1-eps*ga*ga*v*v/D*f*x)/ga]).ravel()
 ts=np.arange(-360,181)/60;sol=solve_ivp(rhs,(-6,3),np.stack([x,s,0*x]).ravel(),method='DOP853',rtol=tol,atol=tol/100,t_eval=ts,max_step=step)
 assert sol.success;Y=sol.y.T.reshape(len(ts),3,-1);assert Y[-1,1].max()<-L
 dest=H/tag/name;dest.mkdir(parents=True,exist_ok=True)
 cfg=dict(id=name,metric='common-motion-flat',c=c,n=n,particles=len(X),geometry=dict(R=2,a=.3,h=.6/np.pi,axis_distance=3,center_speed=.4),start=-6,end=48,integrator='DOP853 on exact invariant px=0, ps=-gamma*v',rtol=tol,atol=tol/100,max_step=step,extension='y-translation symmetry restores the complete cube')
 with h5py.File(dest/'simulation.h5','w') as f:
  f.attrs['config_json']=json.dumps(cfg);f.create_dataset('reference_xz',data=np.column_stack([X,Z]));f.create_dataset('trajectory/tau',data=ts)
  traj=f.create_dataset('trajectory/state',(len(ts),len(X),5),dtype='f8',chunks=(1,len(X),5),compression='lzf',shuffle=True)
  state=np.zeros((len(X),5));state[:,3]=-ga*v
  for k in range(len(ts)):
   state[:,0:2]=Y[k,:2].T;state[:,4]=Y[k,2];traj[k]=state
  f.create_dataset('coast/state',data=state);f['coast'].attrs['tau']=3.
  state[:,1]-=v*45;state[:,4]+=45/ga;f.create_dataset('final/state',data=state);f['final'].attrs['tau']=48.
  summary=dict(id=name,complete=True,particles=len(X),saved_frames=len(ts),wall_seconds=time.perf_counter()-wall,nfev=sol.nfev,final_velocity_chart=[0,0,-v],final_speed_dispersion=0,final_intrinsic_spin=0,zeros='exact consequences of conserved particle momentum, not numerical thresholds',entry_exit_positions_numerically_integrated=True)
  f.attrs['summary_json']=json.dumps(summary);f.attrs['complete']=True
 (dest/'config.json').write_text(json.dumps(cfg,indent=2));(dest/'summary.json').write_text(json.dumps(summary,indent=2));print('COMPLETE',json.dumps(summary),flush=True)
if __name__=='__main__':
 for name,c in [('dust_rel_flip',1.),('dust_si_flip',299792458.)]:
  solve(name,c)
  solve(name,c,n=16,tol=4e-14,step=.01,tag='dust-check')
