import sys,pathlib,json
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'rel'))
from gpu import GPUSolid,source,cp
def exterior_source(code):
    a=code.index('__device__ __forceinline__ Metric metric(');b=code.index('struct Material',a)
    sig=code[a:code.index('{Metric g',a)]
    return code[:a]+sig+'{Metric g{};g.N=1;return g;}\n'+code[b:]

if __name__=='__main__':
    with GPUSolid(n=48,radius=-1,spin=.25,body_speed=.5,speed=0,law='causal',params=dict(mu=.18,lam=0.,muv=.1,relax=.4)) as g:
        g.q[:,2]-=3;g.upload();code=source(g);mods=[]
        for kind,c in [('general',code),('exterior',exterior_source(code))]:
            m=cp.RawModule(code=c,options=('--std=c++17','--fmad=false'));mods.append((kind,m.get_function('quadrature'),m.get_function('gather')))
        reference=None;rows=[]
        for rep in range(3):
            for kind,quad,gather in mods[::1 if rep%2==0 else -1]:
                g.quad=quad;g.gather=gather;g.grhs(g.gy);a=g.gk.get()
                if reference is None:reference=a
                error=float(abs(a-reference).max());assert error<1e-11
                start=cp.cuda.Event();end=cp.cuda.Event();start.record()
                for _ in range(10):g.grhs(g.gy)
                end.record();end.synchronize()
                row=dict(kind=kind,rep=rep,ms=cp.cuda.get_elapsed_time(start,end)/10,error=error,registers=quad.attributes['num_regs'],local_bytes=quad.attributes['local_size_bytes']);rows.append(row);print(row,flush=True)
        (HERE/'exterior-profile.json').write_text(json.dumps(rows,indent=2))
