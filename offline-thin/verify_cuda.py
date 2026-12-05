"""Replay a crossing from a closed CPU trajectory, including its next checkpoint."""
import argparse
import json
from pathlib import Path

import h5py
import numpy as np
from cuda_backend import CudaBody


def replay(path, start_time=0., frames=None):
    maxima = {}
    def compare(name, actual, reference, tolerance):
        error = float(np.max(abs(actual-reference)))
        if not np.isfinite(error) or error>tolerance:
            raise AssertionError(f"{path} {name}: {error} (limit {tolerance})")
        maxima[name] = max(maxima.get(name,0.),error)

    with h5py.File(path,"r") as f:
        cfg = json.loads(f.attrs["config_json"])
        times = f["t"][:]
        marks = sorted(map(int,f["checkpoints"]))
        if "last_checkpoint" in f.attrs:
            marks=[i for i in marks if i<=int(f.attrs["last_checkpoint"])]
        start = min(marks[:-1],key=lambda i:abs(times[i]-start_time))
        next_checkpoint = marks[marks.index(start)+1]
        stop = next_checkpoint if frames is None else min(next_checkpoint,start+frames)
        qv = f["q_v"][start]
        if qv[:,2].min()>0:
            raise ValueError("Select a checkpoint after first contact")
        rel = cfg["case"]=="rel"
        rho = 1. if rel else cfg["reference_density_SI"]
        gpu = CudaBody(f["tetrahedra"][:],f["shape_gradients"][:],qv,
                       f[f"checkpoints/{start}"][:],1/cfg["c_m_s"]**2,
                       cfg["mouth_speed_m_s"],cfg["axis_distance_m"])
        stress = f["stress_m2_s2" if rel else "stress_Pa"]
        substeps = round(1/(cfg["Hz"]*cfg["dt"]))
        for i in range(start,stop+1):
            if i>start:
                gpu.steps(cfg["dt"],substeps)
            energy,_ = gpu.diagnose()
            compare("energy",energy,f["canonical_energy_specific"][i],1e-10)
            compare("position",gpu.qv[:,:3].get(),f["q_v"][i,:,:3],1e-9)
            compare("velocity",gpu.qv[:,3:].get(),f["q_v"][i,:,3:],1e-9)
            components,stretch,*_ = gpu.output_fields(rho)
            compare("stress",components,stress[i],1e-9*rho)
            compare("stretch",stretch,f["principal_stretches"][i],1e-9)
        if stop==next_checkpoint:
            compare("internal",gpu.z.get(),f[f"checkpoints/{stop}"][:],1e-9)
    return dict(source=str(path),start=times[start],end=times[stop],frames=stop-start+1,
                max_absolute_difference=maxima)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files",type=Path,nargs="+")
    parser.add_argument("--start-time",type=float,default=0.)
    parser.add_argument("--frames",type=int)
    args=parser.parse_args()
    for path in args.files:
        print(json.dumps(replay(path,args.start_time,args.frames),ensure_ascii=False),flush=True)
