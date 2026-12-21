"""Spatial metric on a diameter cut, including the two banks through the axis."""
from pathlib import Path
import numpy as np
import json,sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


SOURCES = {0:"full_05", 758:"full_16", 1014:"controls/full_06",
           1036:"pilot_v9c", 1270:"full_16", 1484:"full_16"}
from geometry import metric,L
from cartesian import _solve_face,_face

H=.3/L
D=2./H
def read(n,run):
    p=Path('E:/portal_nr')/run/f"checkpoint_{n:012d}.npz"
    with np.load(p) as f:
        m=json.loads(f['__portal_checkpoint__'].tobytes())
        q=m['info']
        assert m['step']==n and q['restart_phase']=='synchronized'
        assert q['D']==D and q['h_m']==H
        assert q['pairs'][4:8]==[[1,1],[1,2],[1,3],[2,2]]
        x,y=map(np.array,q['axes_xy'])
        print(n,q.get('atlas',{}).get('cut'),q.get('atlas',{}).get('h'),q['guard'],flush=True)
        cuts=f['metric'][[4,5,7]][:,:,:, [0,20,32,64,84,96]]
        ex=f['exterior'][[4,5,6,7,8,9]] if 'atlas' in q else np.empty(0)
        np.savez_compressed(HERE/f"plane_{n}.npz",x=x,y=y,cuts=cuts,channels=[0,20,32,64,84,96],external=ex,
                       meta=json.dumps(q.get('atlas',{})),t=q['times'][-1]*H,run=run)
        print(n,cuts.shape,ex.shape,flush=True)

if __name__=='__main__':
    for n in list(map(int,sys.argv[1:])) or [1484,758,1014,1036,1270,0]:
        read(n,SOURCES[n])
