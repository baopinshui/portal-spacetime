"""Locate the first constitutive stop in three short, aligned 3-D evolutions."""
from pathlib import Path
import json
import numpy as np
from adaptive import build,Policy,remap,guard_peak
from solver import Config,Solver,cp


def run(r,nz=None):
    c=Config(sx=16*r,sy=16*r,nz=nz or 12*r,amp=.008,cx=.18,cy=-.09,radius=1.17,dt=.0224/r)
    p=Policy(epoch=40*r)
    old=state=None
    guard=0.
    for i in range(5):
        j=i*p.epoch
        q=build(c,p,j,old,None if state is None else state['metric'])
        s=Solver(c,remap(state,old,q),j,mesh=q,cut=True,check_sound=True)
        s.stage()
        s._check('initial')
        for k in range(p.epoch):
            prev=s.step
            try:
                s.evolve(prepared=True)
                s.stage()
                s._check('completed state')
            except FloatingPointError:
                if not s.event:raise
                return dict(r=r,last=prev,tau=prev*s.dt,guard=guard,event=s.event)
            if s.step%(4*r)==0:
                guard=max(guard,guard_peak(s.U.get()))
        print(r,s.step,q.shape,guard,flush=True)
        state=s.snapshot()
        old=q.info
        del s
        cp.get_default_memory_pool().free_all_blocks()
    return dict(r=r,last=(i+1)*p.epoch,tau=(i+1)*p.epoch*c.dt,guard=guard,event=None)


if __name__=='__main__':
    checks=[]
    for r,nz in ((1,12),(2,24),(3,36),(2,128)):
        row=run(r,nz)
        row['nz']=nz
        print(row,flush=True)
        checks.append(row)
        Path(__file__).with_name('sound_limit.json').write_text(json.dumps(checks,indent=2)+'\n')
        cp.get_default_memory_pool().free_all_blocks()
