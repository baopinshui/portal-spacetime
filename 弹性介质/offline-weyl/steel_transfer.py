"""Recover the last flushed steel frame from its complete material checkpoint."""
import json, sys, os
from pathlib import Path
import h5py
import numpy as np
from solver import Solver, FPS, FRONT, A

def recover(folder):
    base=folder/'explicit-original'
    s=Solver('steel')
    with h5py.File(base/'checkpoint.h5','r') as h:
        if json.loads(h.attrs['config'])!=s.config:raise ValueError('Incompatible explicit steel parameters')
        for k,v in s.a.items():v.set(h[k][:])
        frame,within=int(h.attrs['frame']),int(h.attrs['within'])
        start=float(h['g'][5])
    per=s.config['substeps']
    replay=0
    with h5py.File(base/'simulation.h5','r') as h:
        tr=h['trajectory']
        for key,v in [('tetrahedra',s.cells),('representative_full_id',s.reps),('transform',s.transform)]:
            np.testing.assert_array_equal(v,h[key][:])
        last=int(h.attrs['frame'])
        while frame<last:
            count=min(64,per-within)
            s.advance(count)
            replay+=count;within+=count
            if within==per:
                frame+=1;within=0
                s.a['g'][5]=frame/FPS
                for key,v in [('q',s.a['q'].get()),('p',s.a['p'].get()[:,:3]),('g',s.a['g'].get()),
                              ('fields',s.a['diag'].get().astype('f4'))]:
                    np.testing.assert_array_equal(v,tr[key][frame],err_msg=key)
        if within or int(s.a['g'][4])!=(frame-round(FRONT*FPS))*per:raise ValueError('Expected a full frame')
    cfg=s.config
    data={k:v.get() for k,v in s.a.items()}
    if not all(np.all(np.isfinite(v)) for v in data.values()):raise ArithmeticError('Non-finite handoff')
    g=data['g']
    if g[0]!=.5 or g[2]!=0 or g[3]<0 or data['q'][:,2].min()<=A:raise ValueError('Gate still moving or body still in throat')
    path=folder/'steel-handoff.h5'
    if path.exists():raise FileExistsError(path)
    with h5py.File(path.with_suffix('.new.h5'),'w') as h:
        h.attrs.update(config=json.dumps(cfg),frame=frame,within=0,replayed_steps=replay,source_time=start)
        for k,v in data.items():h.create_dataset(k,data=v)
    os.replace(path.with_suffix('.new.h5'),path)
    print('verified',replay,frame,s.summary())
    a=data['acc']
    print('peak dp/dt',np.linalg.norm(a[:,:3],axis=1).max(),'contact',np.count_nonzero(a[:,3]))
if __name__=='__main__':recover(Path(sys.argv[1]))
