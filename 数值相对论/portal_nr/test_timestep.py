"""Isolate the temporal error by changing only the RK step, at fixed grid."""
import json
from dataclasses import replace
from pathlib import Path
from solver import Solver,Config
from io_nr import load_checkpoint
import numpy as np


def compare_dt():
    count,info,last=load_checkpoint(Path(__file__).resolve().parent/'sample')
    config=Config(**info['config'])
    a=[last]
    for m in (2,4):
        s=Solver(replace(config,dt=config.dt/m))
        for _ in range(m*count):s.evolve()
        a.append(s.snapshot())
        del s
    result={}
    for key in ('metric','material'):
        diff=[z[key]-y[key] for y,z in zip(a,a[1:])]
        for i,name in enumerate(('field','velocity')):
            err=[np.split(x,2)[i] for x in diff]
            rms=[float(np.sqrt(np.mean(x*x))) for x in err]
            result[key+'_'+name]=dict(rms=rms,order=float(np.log2(rms[0]/rms[1])),
                                         max=[float(abs(x).max()) for x in err])
    return result


if __name__=='__main__':
    print(json.dumps(compare_dt(),indent=2))
