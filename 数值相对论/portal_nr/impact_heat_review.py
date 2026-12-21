"""Independent thermal ledgers and geodesic checks on completed joint steps."""
import argparse
import json
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_bridge_coupled as cs,impact_bridge_rays as rays
else:
    import impact_bridge_coupled as cs,impact_bridge_rays as rays


def summarize(folder):
    """Per-phase changes. The outer patch is counted once, before reflection."""
    folder=Path(folder)
    plan=json.loads((folder/'plan.json').read_text())
    lines=[json.loads(line) for line in (folder/'steps.jsonl').read_text().splitlines()]
    if not lines or not all(r.get('thermal') for r in plan['sectors']):
        raise ValueError('need completed thermal intervals')
    result=dict(s0=plan['s'],s1=lines[-1]['s'],cycles=len(lines))
    for j,region in enumerate(('outer','central')):
        seq=[step for cycle in lines for step in cycle['native'][j] if 'wave' in step]
        def total(name):return np.sum([r[name] for r in seq],axis=0)
        if not seq:continue
        counts=total('contact_counts')
        J=total('impulse')
        H,W=total('impact_heat'),total('wave_heat')
        E=np.array(lines[-1]['children'][j]['stored_heat'])
        if plan['s']<=0.:start=np.zeros(2)
        else:
            start=np.array(seq[0]['stored_heat'])-seq[0]['impact_heat']-seq[0]['wave_heat']
        result[region]=dict(steps=len(seq),impulse=J.tolist(),
            impact=H.tolist(),wave=W.tolist(),stored=E.tolist(),
            initial=start.tolist(),storage_error=(E-start-H-W).tolist(),
            minimum_gap=min(r['gap'] for r in seq),
            peak_speed=max(r['instant_face_speed'] for r in seq),
            peak_work_residual=max(r['impact_energy_defect'] for r in seq),
            peak_wave_energy_error=max(r['wave']['energy_error'] for r in seq),
            peak_wave_momentum_error=max(r['wave']['momentum_error'] for r in seq),
            counts=counts.tolist(),
            row_peak=max(max(q['children'][j]['row_error_components']) for q in lines),
            energy_change=max(max(map(abs,q['children'][j]['relative_energy'])) for q in lines))
    collar=[q[side]['parent']['wave'] for q in lines for side in ('left','right')]
    result['ring_added_unscaled']=np.sum([r['heat_added'] for r in collar],axis=0).tolist()
    return result


def ray_check(previous,current,ds):
    """One additional short interval in RAM. The middle slice is a restart."""
    if not np.isfinite(ds) or ds<=0.:raise ValueError('need a positive interval')
    a=cs.Bundle.load(previous)
    histories={name:rays.History(a,name) for name in ('outer','central')}
    del a
    b=cs.Bundle.load(current)
    for history in histories.values():history.capture(b)
    row=b.advance(ds,cfl=.1)
    out=dict(ds=row['ds'],s=b.grid.s)
    for chart,h in histories.items():
        h.capture(b)
        start=np.zeros(3) if chart=='central' else np.array([0.,np.sqrt(3.),0.])
        ray=rays.audit.Ray(h,11,start=start)
        out[chart]=dict(rays.audit._seams(h,ray),times=h.t.tolist(),
                        peak_null=float(np.max(abs(ray.null))))
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--rays',nargs=2,type=Path,metavar=('PREVIOUS','CURRENT'))
    p.add_argument('--ds',type=float,default=1.e-6)
    args=p.parse_args()
    report=summarize(args.folder)
    if args.rays:report['rays']=ray_check(*args.rays,args.ds)
    print(json.dumps(report,indent=2,allow_nan=False))
