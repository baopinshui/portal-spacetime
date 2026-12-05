from pathlib import Path
import json,sys,time
import numpy as np,h5py
from highres_reader import restore
O=Path(__file__).resolve().parent;H=O/'highres';names=sys.argv[1:] or ['rel_center','soft_center','rel_roll','si_soft_roll','rel_flip_edge_far'];reports={}
dest=H/'restore-verification.json'
if dest.exists():reports=json.loads(dest.read_text())
for name in names:
 if name in reports:continue
 path=H/'production'/name/'simulation.h5';wall=time.perf_counter()
 with h5py.File(path) as f:
  assert f.attrs['complete'];ts=f['trajectory/tau'][:];k=int(np.argmin(abs(ts)))+1;t=float(ts[k]);q=f['trajectory/q'][k];v=f['trajectory/v'][k];saved=f['final/state'][:]
 s,cfg=restore(path)
 with s:assert np.array_equal(s.y,saved)
 s,_=restore(path,t)
 with s:
  errq=float(abs(s.q-q).max());errv=float(abs(s.v-v).max());assert max(errq,errv)<2e-9
 reports[name]=dict(final_state_bitwise=True,replay_tau=t,CPU_replay_vs_GPU_saved_position_max=errq,CPU_replay_vs_GPU_saved_velocity_max=errv,seconds=time.perf_counter()-wall)
 print(name,json.dumps(reports[name]),flush=True);dest.write_text(json.dumps(reports,indent=2))
