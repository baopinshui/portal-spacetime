from pathlib import Path
import sys,numpy as np,h5py
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parents[1]/'material-view'))
from export import adjacency,boundary
src=Path('E:/传送门计算结果/钢铁隐式三方向/steel_exterior_radial/steel/simulation.h5')
with h5py.File(src) as f:
 tr=f['trajectory'];T=f['mesh/tets'][:];m=f['mesh/mass'][:];m/=m.sum()
 tri,owner=boundary(adjacency(T),np.ones(len(T),bool))
 used,inv=np.unique(tri.ravel(),return_inverse=True)
 np.savez('topology.npz',tri=inv.reshape(-1,3).astype('i4'),ref=f['mesh/reference'][:][used],times=tr['time'][:])
 for i,t in enumerate(tr['time'][:]):
   q=tr['q'][i];v=tr['v'][i];ff=tr['fields'][i]
   assert not (ff[:,0]>=1).any()
   np.savez(f's{i}.npz',q=q[used],v=v[used],fields=ff[owner],center=m@q,speed=m@v)
   print(i,t,(m@q)[0],(m@v)[0],ff[owner].max(0),ff.max(0))
