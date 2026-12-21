"""Append-only trajectories, committed checkpoints and restart validation."""
import json
from pathlib import Path
import numpy as np
import h5py
from model import fingerprint,source_hashes

class Results:
    def __init__(self,path,solver,resume=False):
        self.path=Path(path);self.solver=solver;c=solver.config
        self.path.parent.mkdir(parents=True,exist_ok=True)
        mode='r+' if resume else 'x'
        self.f=h5py.File(self.path,mode)
        f=self.f
        schema=getattr(solver,'schema','portal-rim-fracture-1')
        if resume:
            if f.attrs['schema']!=schema:
                f.close();raise ValueError('Checkpoint constitutive/integrator schema differs; use a separate output for the implicit run')
            previous=json.loads(f.attrs['config_json'])
            if c['solver']['duration']<=previous['solver']['duration']:
                previous['solver']['duration']=c['solver']['duration']
            if previous!=c or f.attrs['material']!=solver.name:
                f.close();raise ValueError('Checkpoint config/material mismatch')
            if bool(f.attrs.get('complete',False)):
                f.close();raise ValueError('This result is already complete')
            key=f.attrs.get('committed_checkpoint','')
            if not key or key not in f['checkpoints']:
                f.close();raise ValueError('No committed checkpoint to resume')
            cp=f['checkpoints'][key];frame=int(cp.attrs['frame'])
            if cp.attrs['time']>c['solver']['duration']+1e-12:
                f.close();raise ValueError('Checkpoint already past requested endpoint')
            solver.restore({k:cp[k][:] for k in cp},cp.attrs['time'],cp.attrs['steps'])
            for ds in f['trajectory'].values():ds.resize(frame+1,axis=0)
            f.attrs['last_frame']=frame;self.initial_energy=float(f.attrs['initial_energy_J'])
            f.attrs['config_json']=json.dumps(c,ensure_ascii=False)
            f.attrs['config_fingerprint']=fingerprint(c)
        else:
            f.attrs.update(schema=schema,config_json=json.dumps(c,ensure_ascii=False),
                config_fingerprint=fingerprint(c),material=solver.name,sources=json.dumps(source_hashes(),sort_keys=True),
                complete=False,last_frame=-1,committed_checkpoint='')
            f.attrs['coordinate_definition']='Q=(X,Y,Z,W) is the STATIC ISOMETRIC 4D spatial embedding; time is seconds; W is NOT a second time coordinate'
            f.attrs['state_definition']='0:9 internal log strain; 9 alpha; 10 damage; 11 steel initiation alpha; 12 gel history; 13 material dissipation J/m^3_ref; 14 damage dissipation J/m^3_ref'
            f.attrs['field_definition']='damage, equivalent plastic strain, maximum stretch, von Mises Kirchhoff stress Pa'
            if hasattr(solver,'fields'):
                f.attrs['state_definition']='gauss_state[tet,4,15]: entries 0:9 inverse plastic F, 9 alpha, 10 damage, 13 plastic heat, 14 damage heat. state is a display aggregate only. physical/algorithmic are endpoint and algorithmic accelerations.'
            ref=f.create_group('mesh')
            for k in ['reference','tets','edges','te','mass','vol','ell','inv']:
                ref.create_dataset(k,data=solver.host[k],compression='lzf',shuffle=True)
            tr=f.create_group('trajectory');tr.create_dataset('time',(0,),maxshape=(None,),dtype='f8',chunks=True)
            for k in ['q','v']:
                tr.create_dataset(k,(0,solver.nn,4),maxshape=(None,solver.nn,4),dtype='f8',chunks=(1,min(solver.nn,8192),4),compression='lzf',shuffle=True)
            tr.create_dataset('fields',(0,solver.nt,4),maxshape=(None,solver.nt,4),dtype='f4',chunks=(1,min(solver.nt,8192),4),compression='lzf',shuffle=True)
            f.create_group('checkpoints');self.initial_energy=solver.stats()['total_J'];f.attrs['initial_energy_J']=self.initial_energy
        f.flush()

    def frame(self):
        s=self.solver;tr=self.f['trajectory'];i=len(tr['time'])
        for ds in tr.values():ds.resize(i+1,axis=0)
        tr['time'][i]=s.time;tr['q'][i]=s.arr['q'].get();tr['v'][i]=s.arr['v'].get()
        import cupy as cp
        fields=s.fields() if hasattr(s,'fields') else cp.stack([s.arr['state'][:,10],s.arr['state'][:,9],s.arr['diag'][:,1],s.arr['diag'][:,2]],axis=1).astype(cp.float32)
        tr['fields'][i]=fields.get()
        self.f.attrs['last_frame']=i
        return i

    def checkpoint(self,frame):
        s=self.solver;group=self.f['checkpoints'];key=f'frame_{frame:07d}'
        # An uncommitted group is never used for restart, even after an interrupted write.
        pending=key+'_pending'
        if pending in group:del group[pending]
        if key in group and self.f.attrs.get('committed_checkpoint')==key:
            if group[key].attrs['steps']==s.steps and group[key].attrs['time']==s.time:return
            raise ValueError('A committed frame cannot represent two different solver states')
        if key in group:del group[key]
        cp=group.create_group(pending)
        for k,v in s.snapshot().items():cp.create_dataset(k,data=v,compression='lzf',shuffle=True)
        cp.attrs.update(frame=frame,time=s.time,steps=s.steps);self.f.flush()
        group.move(pending,key);self.f.flush();self.f.attrs['committed_checkpoint']=key;self.f.flush()

    def finish(self,result):
        """Persist the exact last validated step, including a non-frame-aligned failure cutoff."""
        f=self.f
        if '_final_pending' in f:del f['_final_pending']
        group=f.create_group('_final_pending')
        key=f.attrs.get('committed_checkpoint','')
        checkpoint=f['checkpoints'].get(key) if key else None
        if checkpoint is not None and checkpoint.attrs['steps']==self.solver.steps and checkpoint.attrs['time']==self.solver.time:
            for key in checkpoint:group[key]=checkpoint[key]
        else:
            for k,v in self.solver.snapshot().items():group.create_dataset(k,data=v,compression='lzf',shuffle=True)
        group.attrs.update(time=self.solver.time,steps=self.solver.steps,summary_json=json.dumps(result))
        f.flush()
        if 'final' in f:del f['final']
        f.move('_final_pending','final');f.flush()
        f.attrs.update(complete=True,termination=result['status'],summary_json=json.dumps(result))
        f.flush()

    def close(self):self.f.close()

def read_frame(path,index=-1):
    with h5py.File(path,'r') as f:
        tr=f['trajectory'];n=int(f.attrs['last_frame'])+1
        if index<0:index+=n
        if index<0 or index>=n:raise IndexError(index)
        return dict(time=float(tr['time'][index]),q=tr['q'][index],v=tr['v'][index],fields=tr['fields'][index],
            tets=f['mesh/tets'][:],mass=f['mesh/mass'][:],config=json.loads(f.attrs['config_json']),material=f.attrs['material'])

def fragments(path,index=-1):
    """Connected components of still load-bearing elements; dead-cell mass is retained."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from model import PAIRS
    x=read_frame(path,index);active=x['tets'][x['fields'][:,0]<1]
    e=active[:,PAIRS].reshape(-1,2);n=len(x['q'])
    graph=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n))
    count,labels=connected_components(graph,directed=False)
    masses=np.bincount(labels,weights=x['mass']);order=np.argsort(-masses)
    return labels,dict(time=x['time'],components=int(count),total_mass_kg=float(masses.sum()),
        largest_masses_kg=masses[order[:30]].tolist(),fully_damaged_elements=int(np.sum(x['fields'][:,0]>=1)))
