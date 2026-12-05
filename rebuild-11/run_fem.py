import sys,json,time
from pathlib import Path
import numpy as np,h5py
O=Path(__file__).resolve().parent
name=sys.argv[1];kind='soft' if 'soft' in name else 'rel';sys.path.insert(0,str(O/kind))
from solid import Solid
n=int(sys.argv[2]) if len(sys.argv)>2 else 8
roll='roll' in name;edge='edge' in name
args=dict(n=n,threads=4,params=dict(mu=.18,lam=0,muv=.1,relax=.4),law='causal',t=-3 if roll else -6,speed=0 if roll else .4,radius=-1 if roll else 2 if edge else 3,offset=1 if edge else 0,spin=.25,body_speed=.5 if roll else 0)
if kind=='soft':args['c']=0 # stable Newtonian limit of true SI c, same material as original
s=Solid(**args);dest=O/'results'/name;dest.mkdir(parents=True,exist_ok=True)
start=s.t;end=60 if roll else 48;dt=1/300;wall=time.perf_counter();times=np.arange(start,end+1e-6,1/30)
config=dict(id=name,metric='common-motion-flat',a=.3,h=.6/np.pi,n=n,dt_max=dt,method='nonlinear causal viscoelastic FEM',c=299792458 if kind=='soft' else 1,SI_limit=kind=='soft',initial=args)
(dest/'config.json').write_text(json.dumps(config,indent=2));maxerr=0;E0=None
with h5py.File(dest/'simulation.h5','w') as f:
 f.attrs['config_json']=json.dumps(config);f.create_dataset('reference',data=s.reference);f.create_dataset('t',data=times)
 q=f.create_dataset('q',(len(times),s.nv,3),dtype='f8',compression='lzf');v=f.create_dataset('v',q.shape,dtype='f8',compression='lzf')
 for i,t in enumerate(times):
  s.advance(float(t),dt);q[i]=s.q;v[i]=s.v
  if i%150==0 or i==len(times)-1:
   d,p,e=s.diag();energy=float(e.sum());E0=energy if E0 is None else E0;err=abs(energy-E0)/max(abs(E0),1e-8);maxerr=max(maxerr,err)
   print(name,round(t,2),'energy_rel',round(err,8),flush=True)
   if not np.isfinite(s.y).all():raise RuntimeError('nonfinite')
  inside=np.abs(s.q[:,2])<.3
  if np.any(np.linalg.norm(s.q[inside,:2],axis=1)>=2):raise RuntimeError('face-only calculation reached rim')
 f.create_dataset('final_state',data=s.y,compression='lzf')
 summary=dict(id=name,n=n,nodes=s.nv,frames=len(times),wall_seconds=time.perf_counter()-wall,max_energy_relative_drift=maxerr,min_final_s=float(s.q[:,2].min()),max_final_s=float(s.q[:,2].max()),complete=True)
 f.attrs['summary_json']=json.dumps(summary)
(dest/'summary.json').write_text(json.dumps(summary,indent=2));print('COMPLETE',json.dumps(summary),flush=True)
