from pathlib import Path
import json,sys,os,time
import numpy as np,h5py
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parents[1]/'material-view'))
from export import adjacency,boundary
from fragments import fragments,centers
src=Path('E:/传送门计算结果/凝胶低速与钢铁三方向-20261119/gel_normal_face/gel/simulation.h5')
out=w/'states';out.mkdir(exist_ok=True)
with h5py.File(src,'r') as f:
 cfg=json.loads(f.attrs['config_json']);g=cfg['geometry']
 assert cfg['body']['speed']==.1 and g['a']==.09
 assert int(f.attrs['last_frame'])>=395
 tr=f['trajectory']
 T=f['mesh/tets'][:];mass=f['mesh/mass'][:]
 v=mass.sum()/cfg['materials']['gel']['rho']/len(mass)
 table=adjacency(T);last=-1
 print('ready',len(T),flush=True)
 t=time.time()
 for i in range(70,395):
    if (out/f'{i}.npz').exists():continue
    assert abs(tr['time'][i]-i/60)<1.e-7
    q=tr['q'][i];fields=tr['fields'][i]
    active=fields[:,0]<1;count=len(active)-int(active.sum())
    if count!=last:
        tri,owner=boundary(table,active)
        small,ids,group,counts,weights,free=fragments(T,active,mass,1)
        keep=~small[tri[:,0]];tri=tri[keep];owner=owner[keep]
        used,inv=np.unique(tri.ravel(),return_inverse=True)
        faces=inv.reshape(-1,3).astype('i4')
        radius=np.cbrt(3*counts*v/(4*np.pi));last=count
    frag=centers(q,ids,group,weights) if len(ids) else np.empty((0,4))
    st=fields[owner,3]
    np.savez(out/'pending.npz',q=q[used],tri=faces,stress=st,failed=count,frags=frag,radius=radius)
    (out/'pending.npz').rename(out/f'{i}.npz')
    if i%10==0:print(i,round(time.time()-t,2),count,len(ids),len(tri),round(float(st.max()),2),flush=True)
