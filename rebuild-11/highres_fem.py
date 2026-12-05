from pathlib import Path
import sys,json,time,hashlib,argparse
import numpy as np,h5py
O=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('name');ap.add_argument('--n',type=int,default=48);ap.add_argument('--dt',type=float,default=1/300);ap.add_argument('--end',type=float);ap.add_argument('--tag',default='production');args=ap.parse_args()
name=args.name;roll='roll' in name;kind='soft' if 'soft' in name else 'rel';sys.path.insert(0,str(O/kind))
from gpu import GPUSolid
from solid import motion_stats,sound_bound
start=-3. if roll else -6.;end=args.end if args.end is not None else 60. if roll else 48.
kwargs=dict(n=args.n,threads=4,params=dict(mu=.18,lam=0,muv=.1,relax=.4),law='causal',t=start,speed=0 if roll else .4,radius=-1 if roll else 2 if 'edge' in name else 3,offset=1 if 'edge' in name else 0,spin=.25,body_speed=.5 if roll else 0)
if kind=='soft':kwargs['c']=0
dest=O/'highres'/args.tag/name;dest.mkdir(parents=True,exist_ok=True)
config=dict(id=name,metric='common-motion-flat',geometry=dict(R=2,a=.3,h=.6/np.pi,L=.3),n=args.n,dt_max=args.dt,start=start,end=end,sample_dt=1/60,backend='CUDA float64',parameters=kwargs,physical_c=299792458 if kind=='soft' else 1,SI_limit=kind=='soft',source_sha256={p:hashlib.sha256((O/kind/p).read_bytes()).hexdigest() for p in ['solver.cpp','solid.py','gpu.py']})
(dest/'config.json').write_text(json.dumps(config,indent=2));wall=time.perf_counter();rows=[];E0=None;nextlog=0
with GPUSolid(**kwargs) as s,h5py.File(dest/'simulation.h5','w') as f:
 assert s.q[:,2].min()>.3
 f.attrs['config_json']=json.dumps(config)
 for k,v in dict(reference=s.reference,mass_weights=s.weights,surface_indices=s.surface).items():f.create_dataset(k,data=v)
 times=start+np.arange(round((end-start)*60)+1)/60
 tr=f.create_group('trajectory');tr.create_dataset('tau',data=times)
 q=tr.create_dataset('q',(len(times),s.nv,3),dtype='f8',chunks=(1,s.nv,3),compression='lzf',shuffle=True)
 v=tr.create_dataset('v',q.shape,dtype='f8',chunks=q.chunks,compression='lzf',shuffle=True)
 checkpoints=f.create_group('checkpoints')
 for i,t in enumerate(times):
  s.advance(float(t),args.dt)
  q[i]=s.q;v[i]=s.v
  inside=abs(s.q[:,2])<=.3
  if np.any(np.linalg.norm(s.q[inside,:2],axis=1)>=2):raise RuntimeError('Matter reached rim')
  if i%12==0 or i==len(times)-1:
   row=s.fast_stats();E0=row['energy'] if E0 is None else E0;row['energy_relative_error']=row['energy']/E0-1;rows.append(row)
   if kind=='rel' and row['sound_speed_upper_bound']>=1:raise RuntimeError('Acoustic causality certificate failed')
   if time.perf_counter()>nextlog:
    prog=dict(id=name,n=args.n,tau=float(t),end=end,wall_seconds=time.perf_counter()-wall,energy_relative_error=row['energy_relative_error'],min_stretch=row['min_stretch'],max_stretch=row['max_stretch'])
    (dest/'progress.json').write_text(json.dumps(prog,indent=2));print(json.dumps(prog),flush=True);nextlog=time.perf_counter()+25
  if i%120==0 or i==len(times)-1:
   s.sync();cp=checkpoints.create_group(str(i));cp.attrs['tau']=float(t);cp.create_dataset('state',data=s.y,compression='lzf',shuffle=True);f.attrs['last_complete_frame']=i;f.flush()
 s.sync();d,p,e=s.diag();last=f.create_group('final');last.attrs['tau']=s.t
 for k,val in dict(state=s.y,quadrature_diagnostics=d,canonical_momentum=p,nodal_energy=e).items():last.create_dataset(k,data=val,compression='lzf',shuffle=True)
 summary=motion_stats(s,d,p,e)|sound_bound(s,d)|dict(id=name,complete=True,metric='common-motion-flat',n=args.n,nodes=s.nv,elements=s.nc,quadrature_points=8*s.nc,frames=len(times),wall_seconds=time.perf_counter()-wall,max_energy_relative_error=max(abs(r['energy_relative_error']) for r in rows),peak_min_stretch=min(r['min_stretch'] for r in rows),peak_max_stretch=max(r['max_stretch'] for r in rows))
 f.attrs['summary_json']=json.dumps(summary);f.attrs['complete']=True
(dest/'summary.json').write_text(json.dumps(summary,indent=2));(dest/'diagnostics.json').write_text(json.dumps(rows,indent=2));print('COMPLETE',json.dumps(summary),flush=True)
