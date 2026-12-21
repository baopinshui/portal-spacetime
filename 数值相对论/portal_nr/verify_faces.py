"""Independent fixed-width strip constraints on the moving-interface experiment."""
from pathlib import Path
import json
from adaptive import build,Policy,remap
from solver import Config,Solver,cp


def level(r):
    c=Config(sx=16*r,sy=16*r,nz=12*r,amp=.008,cx=.18,cy=-.09,radius=1.17,dt=.0224/r)
    p=Policy(epoch=40*r)
    old=state=None
    out=[]
    for i in range(4):
        j=i*p.epoch
        q=build(c,p,j,old,None if state is None else state['metric'])
        s=Solver(c,remap(state,old,q),j,mesh=q,cut=True,check_sound=True)
        for k in range(p.epoch):s.evolve()
        state=s.snapshot()
        d=s.diagnostics(state['metric'],r)
        row={key:v for key,v in d.items() if key.startswith('face_')}
        row.update(tau=s.step*c.dt,reference_band=d['constraint_interface_rms'])
        out.append(row)
        print(r,row,flush=True)
        old=q.info
        del s
        cp.get_default_memory_pool().free_all_blocks()
    return out


if __name__=='__main__':
    data={}
    for r in (1,2,3):
        data[str(16*r)]=level(r)
        Path(__file__).with_name('face_residual.json').write_text(json.dumps(data,indent=2)+'\n')
