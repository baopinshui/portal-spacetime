"""Compare equivalent float64 CUDA register/block choices; no physics changes."""
import sys,pathlib,json,time
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'rel'))
from gpu import GPUSolid,source,cp
kw=dict(n=48,radius=-1,spin=.25,body_speed=.5,speed=0,law='causal',params=dict(mu=.18,lam=0.,muv=.1,relax=.4))
rows=[]
with GPUSolid(**kw) as g:
    g.q[:,2]-=1.4;g.upload();g.grhs(g.gy);reference=g.gk.get()
    for regs in [None,128,96,64,192]:
        opts=('--std=c++17','--fmad=false')+(() if regs is None else ('--maxrregcount='+str(regs),))
        m=cp.RawModule(code=source(g),options=opts);quad=m.get_function('quadrature');gather=m.get_function('gather')
        for threads in [128,64,256]:
            g.quad=quad;g.gather=gather
            def launch():
                pars=tuple(np.float64(g.params[k]) for k in ['mu','lam','muv','relax'])
                quad(((g.nc*8+threads-1)//threads,),(threads,),(g.gy,g.gk,g.force,g.mass,g.stress,g.bad,np.int32(g.n),*pars,np.int32(1),np.int32(0),np.float64(0),np.float64(-1),np.float64(.25)))
                gather(((g.nv+threads-1)//threads,),(threads,),(g.gy,g.gk,g.force,g.mass,g.stress,g.bad,np.int32(g.n)))
            launch();diff=float(abs(g.gk.get()-reference).max());assert diff<2e-11,diff
            times=[]
            for rep in range(2):
                a=cp.cuda.Event();b=cp.cuda.Event();a.record()
                for _ in range(5):launch()
                b.record();b.synchronize();times.append(cp.cuda.get_elapsed_time(a,b)/5)
            row=dict(register_cap=regs,threads=threads,num_regs=quad.attributes['num_regs'],local_bytes=quad.attributes['local_size_bytes'],rhs_ms=min(times),difference=diff)
            rows.append(row);print(json.dumps(row),flush=True)
(HERE/'kernel-profile.json').write_text(json.dumps(rows,indent=2))
