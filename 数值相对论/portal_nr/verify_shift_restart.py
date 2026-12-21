"""Cross the actual full_06 stopping point in an isolated temporary archive.

The production source path and FP64 checkpoint are read-only inputs.
Only the JSON diagnostics survive the temporary directory.
"""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

if __package__:
    from . import production as pr, atlas_replay
else:
    import production as pr
    import atlas_replay


def report(root):
    records=[]
    keys=('max_g00','non_timelike_coordinate_sites','max_delta_g','min_clock_sq',
          'min_det_map','max_sound','material_courant','gravity_courant','guard_peak',
          'constraint_over_source','gauge_rms','strain_frob','face_impedance_min',
          'subcycle_midpoint')
    for log in sorted(root.glob('segment_*/steps.jsonl')):
        for line in log.read_bytes().splitlines():
            row=json.loads(line)
            d=row['diagnostics']
            if 'max_g00' in d:
                records.append(dict(step=row['step'],tau=row['tau'],**{k:d[k] for k in keys}))
    assert records[0]['step']==1279 and records[0]['max_g00']<0
    assert records[1]['step']==1280 and records[1]['max_g00']>0
    assert all(r['min_clock_sq']>0 and r['min_det_map']>0 for r in records)
    last,info,state=pr.load_checkpoint(root)
    assert records[-1]['step']==last and info['restart_phase']=='synchronized'
    assert last>=1281 and np.max(state['metric'][0])>1
    # Compare a full decoded terminal volume to its independently stored FP64 state.
    with atlas_replay.Spacetime(root,capacity=64) as st:
        r=st.reader
        assert r.first==1279 and r.last==last and (np.diff(r.knots)>0).all()
        frame=r.frame(last)
        errors=[max(float(np.max(abs(frame[i]-state['metric'][i]))) for i in range(j,j+10))
                for j in (0,10)]
        tol=json.loads((root/'run.json').read_bytes())['tol']
        assert errors[0]<=tol[0] and errors[1]<=tol[1],(errors,tol)
        del frame,state
        # The same position at which g00 became positive in the old RK substage.
        q=np.array([0.,-1.8407769454627698,84*info['spacing'][3]])
        values=[st.at(t,*q)[0] for t in r.knots]
        g00=np.array([g[0,0] for g in values])
        inv00=np.linalg.inv(values)[:,0,0]
        assert g00[0]<0<g00[1] and g00[-1]>0 and np.max(inv00)<0
        rays=[]
        for substeps in (2,4):
            ray=st.backtrace(st.t_max,q,(0.,1.,0.),substeps=substeps,observer='normal')
            ends=[st.at(t,*x)[0,0,0] for t,x in zip(ray.tau[[0,-1]],ray.xyz[[0,-1]])]
            assert ends[0]>0>ends[1],ends
            assert np.isfinite(ray.frequency).all() and np.min(ray.frequency)>0.
            residual=float(np.max(abs(ray.null)/ray.frequency**2))
            assert residual<1.e-5,residual
            rays.append(dict(substeps=substeps,relative_null=residual,g00_ends=ends,
                             frequency_end=float(ray.frequency[-1]),xyz_end=ray.xyz[-1].tolist()))
        return dict(diagnostics=records,stencil=info['gravity_stencil'],
                    knots=r.knots.tolist(),g00=g00.tolist(),inv00=inv00.tolist(),
                    max_decode_error=errors,tolerance=tol,rays=rays)


def verify(checkpoint,scratch):
    step,info,state=pr.load_checkpoint(checkpoint)
    assert step==1279 and info['restart_phase']=='synchronized'
    c=pr.Config(**info['config'])
    p=pr.Policy(**info['policy'])
    start=[(step,info,state)]
    del state
    with tempfile.TemporaryDirectory(dir=scratch,prefix='portal-shift-') as tmp:
        root=Path(tmp)
        outcome=pr.evolve(c,p,root,9,restart=start.pop(),check_every=4,checkpoint_every=32,
                          warn_surface=True,raw=False,tol=1.e-8,window=4,reserve=2*2**30,
                          fingerprint=True)
        assert outcome['last']==1288 and outcome['event'] is None,outcome
        pr.cp.get_default_memory_pool().free_all_blocks()
        result=report(root)
        result.update(checkpoint=str(checkpoint),run=outcome)
        return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint',type=Path)
    parser.add_argument('--scratch',type=Path)
    parser.add_argument('--json',type=Path,required=True)
    args=parser.parse_args()
    result=verify(args.checkpoint,args.scratch)
    args.json.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
    print('Readback',result['max_decode_error'],result['rays'])
