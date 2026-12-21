"""Time audited CUDA steps from a read-only HDF5 snapshot; omit setup and I/O."""
import argparse,json,sys,time
from pathlib import Path
import h5py,numpy as np
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('solver',type=Path)
parser.add_argument('h5',type=Path)
parser.add_argument('key')
parser.add_argument('output',type=Path)
parser.add_argument('--frames',type=int,default=1)
parser.add_argument('--fast',action='store_true')
args=parser.parse_args()
sys.path.insert(0,str(args.solver.resolve()))
from model import plan
from run import checked_step
from backend import Solver,cp
with h5py.File(args.h5,'r') as file:
    c=json.loads(file.attrs['config_json'])
    ck=file['checkpoints'][args.key]
    data={k:ck[k][:] for k in ['q','v','state']}
    initial_energy=float(file.attrs['initial_energy_J'])
    start=float(ck.attrs['time'])
    steps=int(ck.attrs['steps'])
s=Solver(c,'gel')
p=plan(c,'gel',gel_mode='fast') if args.fast else plan(c,'gel')
dt=p['dt_seconds']
count=p['steps_per_frame']*args.frames
def reset():
    s.restore(data,start,steps)
reset()
checked_step(s,dt,initial_energy)
reset()
cp.cuda.Stream.null.synchronize()
before=time.perf_counter()
maxerr=0.
for k in range(count):
    maxerr=max(maxerr,checked_step(s,dt,initial_energy))
elapsed=time.perf_counter()-before
row=dict(start=start,duration=count*dt,steps=count,dt=dt,wall_s=elapsed,max_energy_error=maxerr,end=s.stats())
print(json.dumps(row),flush=True)
args.output.with_suffix('.json').write_text(json.dumps(row,indent=2))
np.savez(args.output.with_suffix('.npz'),q=s.arr['q'].get(),v=s.arr['v'].get(),damage=s.arr['state'][:,10].get())
