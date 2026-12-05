from pathlib import Path
import sys,json,time
import numpy as np
O=Path(__file__).resolve().parent;kind=sys.argv[1];sys.path.insert(0,str(O/kind))
from solid import Solid,motion_stats,sound_bound
from gpu import GPUSolid
rows=[]
for roll in [False,True]:
 args=dict(n=4,threads=2,params=dict(mu=.18,lam=0,muv=.1,relax=.4),law='causal',t=-3 if roll else -6,speed=0 if roll else .4,radius=-1 if roll else 3,spin=.25,body_speed=.5 if roll else 0)
 if kind=='soft':args['c']=0
 with GPUSolid(**args) as gpu,Solid(**args) as cpu:
  # Evolve through the throat on CPU, then compare the two complete RHS kernels.
  cpu.advance(.3,1/300);gpu.y[:]=cpu.y
  from solid import settime
  settime(gpu.h,cpu.t);gpu.upload();gpu.grhs(gpu.gy)
  err=float(np.max(np.abs(gpu.gk.get()-cpu.derivative())))
  a=gpu.fast_stats();d,p,e=cpu.diag();b=motion_stats(cpu,d,p,e)|sound_bound(cpu,d)
  dg=max(abs(a[k]-b[k]) for k in ['energy','min_J','max_J','max_speed','sound_speed_upper_bound'])
  gpu.advance(.35,1/600);cpu.advance(.35,1/600);gpu.sync();trajectory=float(np.max(abs(gpu.y-cpu.y)))
  assert err<2e-10 and dg<2e-10 and trajectory<2e-10,(err,dg,trajectory)
  rows.append(dict(roll=roll,rhs_max_difference=err,diagnostic_max_difference=dg,state_max_difference=trajectory))
out=O/'highres';out.mkdir(exist_ok=True);(out/(kind+'-gpu-validation.json')).write_text(json.dumps(rows,indent=2));print(kind,json.dumps(rows),flush=True)
