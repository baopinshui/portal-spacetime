from pathlib import Path
import sys,json
import numpy as np,h5py
O=Path(__file__).resolve().parent;roll=sys.argv[1]=='roll';kind='hardroll' if roll else 'hardflip'
sys.path.insert(0,str(O/kind));from hard_reader import reconstruct
src=O/kind/'results'/('hard_p4_dt120' if roll else 'hard_center_p4_dt120')/'simulation.h5'
dest=O/'results'/('si_hard_roll' if roll else 'hard_center');dest.mkdir(exist_ok=True)
z,y,x=np.meshgrid(*[np.linspace(-.44,.44,9)]*3,indexing='ij');A=np.stack([x,y,z],-1).reshape(-1,3)
with h5py.File(src) as f,h5py.File(dest/'simulation.h5','w') as out:
 summary=json.loads(f.attrs['summary_json']);summary.update(metric='common-motion-flat',a=.3,h=.6/np.pi,complete=True)
 ids=np.arange(0,len(f['t']),4);ts=f['t'][:][ids];Q=[];V=[]
 for k in ids:
  state=dict(rigid=f['rigid_state'][k],elastic=f['elastic_state'][k],eigenvectors=f['eigenvectors'][:],summary=summary)
  if roll:
   from hard import averages,OMEGA
   state.update(omega=OMEGA*averages(state['rigid'][0])[0],basis_indices=f['basis_indices'][:])
  values=reconstruct(state,A);Q.append(values['q']);V.append(values['v'])
 for key,val in dict(t=ts,q=Q,v=V,reference=A).items():out.create_dataset(key,data=val,compression='lzf')
 for key in f:out.create_dataset('modal_'+key,data=f[key][:],compression='lzf')
 out.attrs['summary_json']=json.dumps(summary)
 assert np.isfinite(Q).all()
(dest/'summary.json').write_text(json.dumps(summary,indent=2));print('Exported',dest)
