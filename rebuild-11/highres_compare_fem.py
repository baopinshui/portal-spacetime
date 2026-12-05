from pathlib import Path
import json,sys,numpy as np,h5py
O=Path(__file__).resolve().parent;H=O/'highres'
names=sys.argv[1:] or ['rel_center','soft_center','rel_roll','si_soft_roll','rel_flip_edge_far'];results={}
if (H/'fem-convergence.json').exists():results=json.loads((H/'fem-convergence.json').read_text())
for name in names:
 if name in results:continue
 paths=[H/tag/name/'simulation.h5' for tag in ['production','space24','time24']]
 with h5py.File(paths[0]) as fine,h5py.File(paths[1]) as coarse,h5py.File(paths[2]) as half:
  for f in [fine,coarse,half]:assert f.attrs['complete']
  t=fine['trajectory/tau'][:];tc=coarse['trajectory/tau'][:];th=half['trajectory/tau'][:];assert np.max(abs(t-tc))<1e-11 and np.max(abs(t[:len(th)]-th))<1e-11
  rows=[]
  for k in np.unique(np.r_[np.arange(0,len(t),6),len(t)-1]):
   a=fine['trajectory/q'][k].reshape(49,49,49,3)[::2,::2,::2].reshape(-1,3);b=coarse['trajectory/q'][k]
   va=fine['trajectory/v'][k].reshape(49,49,49,3)[::2,::2,::2].reshape(-1,3);vb=coarse['trajectory/v'][k]
   rows.append(dict(t=float(t[k]),position_rms=float(np.sqrt(np.mean(np.sum((a-b)**2,axis=1)))),position_max=float(np.linalg.norm(a-b,axis=1).max()),velocity_rms=float(np.sqrt(np.mean(np.sum((va-vb)**2,axis=1))))))
  time_rows=[]
  for k in np.unique(np.r_[np.arange(0,len(th),6),len(th)-1]):
   a=coarse['trajectory/q'][k];b=half['trajectory/q'][k];va=coarse['trajectory/v'][k];vb=half['trajectory/v'][k]
   time_rows.append(dict(t=float(th[k]),position_rms=float(np.sqrt(np.mean(np.sum((a-b)**2,axis=1)))),position_max=float(np.linalg.norm(a-b,axis=1).max()),velocity_rms=float(np.sqrt(np.mean(np.sum((va-vb)**2,axis=1))))))
  passage=[r for r in rows if r['t']<=8]
  results[name]=dict(spatial_n24_vs_n48=dict(whole_run_max_position_rms=max(r['position_rms'] for r in rows),passage_max_position_rms=max(r['position_rms'] for r in passage),whole_run_max_position_error=max(r['position_max'] for r in rows),max_velocity_rms=max(r['velocity_rms'] for r in rows),rows=rows),temporal_dt300_vs600_n24=dict(max_position_rms=max(r['position_rms'] for r in time_rows),max_position_error=max(r['position_max'] for r in time_rows),max_velocity_rms=max(r['velocity_rms'] for r in time_rows),rows=time_rows),precision_claim='observed refinements; not rigorous continuum error bounds')
  sf=json.loads(fine.attrs['summary_json']);sc=json.loads(coarse.attrs['summary_json']);obs={}
  for key in ['center_velocity','omega_rest_chart','rest_spin_angular_momentum_chart']:
   a=np.array(sf[key]);b=np.array(sc[key]);obs[key]=dict(n48=a.tolist(),n24=b.tolist(),difference_norm=float(np.linalg.norm(a-b)))
  results[name]['final_observables']=obs
  assert np.isfinite([r['position_rms'] for r in rows]).all()
 print(name,json.dumps({k:{a:b for a,b in v.items() if a!='rows'} if isinstance(v,dict) else v for k,v in results[name].items()}),flush=True)
(H/'fem-convergence.json').write_text(json.dumps(results,indent=2))
