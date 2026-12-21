"""Read-only validation of a short production-scale v5 branch."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from adaptive_io import load_checkpoint
from atlas_replay import Spacetime
from exterior_io import read


def compare(a,b):
    errors=[]
    for start in (0,10):
        errors.append(float(max(np.abs(a[i]-b[i]).max() for i in range(start,start+10))))
    return errors


def verify(root):
    root=Path(root)
    parts=sorted(root.glob('segment_*'))
    result={}
    steps=[]
    for seg in parts:
        for line in (seg/'steps.jsonl').read_text(encoding='utf8').splitlines():
            row=json.loads(line)
            d=row['diagnostics']
            steps.append(dict(step=row['step'],tau=row['tau'],**{k:d[k] for k in (
                'step_dt','next_dt','subcycle_midpoint','gravity_courant','material_courant',
                'material_acoustic_courant','guard_peak','overlap_peak','edge_metric_defect',
                'exterior_gauge','exterior_bytes','strain_frob','face_impedance_min',
                'min_det_map','face_signed_rms','constraint_rms','gauge_rms') if k in d}))
    result['steps']=steps
    with Spacetime(root) as st:
        r=st.reader
        info=r.info_at(r.last)
        spec=info['atlas']
        result.update(first=r.first,last=r.last,knots=r.knots.tolist(),device=info['device'],
                      shape=info['shape'],ale=info.get('ale_report'),cut=spec['cut'],
                      base=len(spec['base']),fine=len(spec['fine']),front=spec['front'])
        n,ci,state=load_checkpoint(root)
        if n!=r.last or ci['times'][-1]!=st.t_max:raise ValueError('inconsistent restart time')
        result['collar_max_error_at_last']=compare(state['metric'],r.frame(n))
        result['exterior_max_error_at_last']=compare(state['exterior'],read(parts[-1],n))
        del state
        for k in ('collar_max_error_at_last','exterior_max_error_at_last'):
            if any(x>bound for x,bound in zip(result[k],(1.e-8,1.e-6))):
                raise ValueError('archive error outside requested tolerance')
        regions={}
        for radius in (6.3,7.4,8.2):
            diffs=[]
            for s in range(2):
                for a in np.arange(0.,2*np.pi,np.pi/3):
                    for b in np.arange(.3,2*np.pi,np.pi/2):
                        rho=st.D+radius*math.cos(a)
                        diffs.append(st.overlap_difference(st.t_max,s,rho*math.cos(b),
                                                           rho*math.sin(b),radius*math.sin(a)))
            regions[str(radius)]=dict(samples=len(diffs),max_abs=np.max(abs(np.array(diffs)),axis=(0,2,3)).tolist())
        result['overlap_g_dt_dx_dy_dz']=regions
        rays=[]
        for sheet,q,v in ((0,(st.D+7.,0,0),(1.,0,0)),(1,(0.,0.,.001),(0.,0.,1.)),
                          (None,(0.,0.,0.),(1.,0.,0.))):
            a,b=[st.backtrace(st.t_max,q,v,sheet=sheet,substeps=k) for k in (1,2)]
            rays.append(dict(start=q,sheet=sheet,end_sheet=int(b.sheet[-1]),
                             max_null=float(abs(b.null).max()),endpoint_difference=float(np.linalg.norm(
                             b.xyz[-1]-a.xyz[-1])),sample_count=len(b.tau)))
        result['rays']=rays
    result['files_bytes']=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
    result['checkpoints_bytes']=sum(p.stat().st_size for p in root.glob('checkpoint*.npz'))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(args.archive),indent=2,allow_nan=False))
