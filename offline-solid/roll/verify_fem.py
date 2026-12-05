import sys,json,pathlib
import numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).parent/sys.argv[1]))
from gpu import GPUSolid,Solid
params=dict(mu=.18,lam=0.,muv=.10,relax=.4)
kw=dict(n=4,t=-3,radius=-1,spin=.25,body_speed=.5,law='causal',params=params)
with GPUSolid(**kw) as gpu,Solid(**kw) as cpu:
    d,p,e=cpu.diag()
    strain=float(abs(d[...,:9].reshape(-1,3,3)-np.eye(3)).max())
    assert strain<2e-13,strain
    gpu.grhs(gpu.gy);rhs_error=float(abs(gpu.gk.get()-cpu.derivative()).max())
    assert rhs_error<2e-11,rhs_error
    gpu.advance(3,.01);cpu.advance(3,.01);gpu.sync()
    state_error=float(abs(gpu.y-cpu.y).max());assert state_error<2e-10,state_error
    row=gpu.fast_stats()
    assert abs(row['angular_momentum'][2])<2e-7,row
    out=dict(initial_rest_strain_error=strain,cpu_gpu_rhs_difference=rhs_error,cpu_gpu_state_difference=state_error,final=row)
    (pathlib.Path(__file__).parent/sys.argv[1]/'verification.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(out),flush=True)
