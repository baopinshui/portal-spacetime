"""Short v4 capacity probes. No production run is opened by this module."""
import argparse
import json
from pathlib import Path
import tempfile
from time import perf_counter
import numpy as np
from solver import Mesh,Solver,cp
from production import profile,build,footprint,plan,evolve,load_checkpoint,guard_peak
from adaptive_io import Spacetime


def largest(c,p):
    q=build(c,p,through=1024)
    cap=footprint(q,8,True,True)
    def split(axis,h):
        ids=np.flatnonzero(np.diff(axis)>=(2-1.e-10)*h)
        return np.sort(np.r_[axis,.5*(axis[ids]+axis[ids+1])])
    full=Mesh(c).adapt(split(q.x,q.dx),split(q.y,q.dy))
    assert list(full.shape)==cap['shape']
    before=cp.cuda.runtime.memGetInfo()[0]
    if before<cap['device']+512*2**20:raise MemoryError('peak probe needs a free GPU')
    s=Solver(c,mesh=full,cut=True,causal=True)
    s.stage()
    s._check('initial')
    t=perf_counter()
    s.evolve(prepared=True)
    s.stage(check=True)
    s._check('final')
    seconds=perf_counter()-t
    f=s.U.get()
    d=s.diagnostics(f,stride=3,prepared=True)
    assert s.bytes_device<=cap['device']
    assert guard_peak(f)<p.edge_tol and 0<d['min_sound']<d['max_sound']<1
    return dict(shape=full.shape,device_bytes=s.bytes_device,free_before=before,
                free_after=cp.cuda.runtime.memGetInfo()[0],seconds=seconds,guard=guard_peak(f),stats=d)


def disk(c,p,root):
    root=Path(root).resolve(strict=True)
    estimate=plan(c,p,0,1024,root,8,True,128,int(2.2e12),int(50e9))
    with tempfile.TemporaryDirectory(prefix='nr_v4_probe_',dir=root) as tmp:
        path=Path(tmp).resolve()
        assert path.parent==root and path.name.startswith('nr_v4_probe_')
        summary=evolve(c,p,path,3,raw=True,check_every=3,stride=3,
                       checkpoint_every=128,budget=int(5e9),reserve=int(50e9),fingerprint=True)
        step,info,data=load_checkpoint(path)
        assert step==3
        with Spacetime(path) as st:
            a=st.reader.frame(step)
            assert np.array_equal(a.view(np.uint64),data['metric'].view(np.uint64))
            ray=st.backtrace(st.t_max,(1.77,.13,.01),(1.,0.,.01))
            summary['max_null']=float(np.max(abs(ray.null)))
        summary['write_MB_s']=summary['archive_bytes']/1.e6/summary['seconds']['archive']
    return dict(planned=estimate,first_three_steps=summary)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disk',type=Path,help='Existing directory for a temporary raw archive. Otherwise test the largest grid.')
    args=parser.parse_args()
    c,p=profile()
    name='v4_disk.json' if args.disk else 'v4_peak.json'
    report=disk(c,p,args.disk) if args.disk else largest(c,p)
    Path(__file__).with_name(name).write_text(json.dumps(report,indent=2)+'\n')
    print(report)
