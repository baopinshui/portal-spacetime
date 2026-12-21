"""Offline same-time comparisons of capped v17 runs. Never starts a solver."""
from pathlib import Path
import argparse
import json
import numpy as np


def records(folder):
    return [json.loads(line) for line in (Path(folder)/'steps.jsonl').read_text().splitlines()]


def summary(rows):
    t=np.array([r['s'] for r in rows])
    h=np.array([r['ds'] for r in rows])
    if not np.all(np.diff(t)>0.) or not np.allclose(np.diff(t),h[1:],rtol=1.e-11,atol=1.e-15):
        raise ValueError('noncontiguous log')
    m=[r['material'][0] for r in rows]
    def values(k):return np.array([x[k] for x in m])
    boxes=[q for r in rows for q in r.get('refinement',[])]
    metrics=[f for r in rows for f in r['geometry']]+boxes
    q=rows[-1]
    return dict(start=t[0]-h[0],end=t[-1],steps=len(rows),
        material_steps=sum(r.get('substeps',1) for r in m),
        timed_seconds_after_first=sum(r['seconds'] for r in rows[1:]),
        cfl_material=values('cfl').max(),min_cell_volume=values('cell_volume_lower').min(),
        max_speed=values('max_speed').max(),max_penetration=float(abs(values('gap').min())),
        max_contact_balance=values('error').max(),max_heat_balance=max(x['waves']['energy_error'] for x in m),
        impulse=values('impulse').sum(0).tolist(),heat=m[-1]['heat'],
        sum_energy_defect=values('energy_defect').sum(0).tolist(),
        unsigned_energy_defect=abs(values('energy_defect')).sum(0).tolist(),
        total_energy=m[-1]['energy'],min_minus_gss=min(r['min_minus_gss'] for r in rows+boxes),
        min_spatial_det=min(r['min_spatial_det'] for r in rows+boxes),
        max_constraint=max(r['max_constraint'] for r in rows),
        last_constraint=q['max_constraint'],raw_max=max(f['constraint_raw_max'] for f in metrics),
        last_energy_rms=[f['energy_raw_rms'] for f in q['geometry']],
        last_momentum_rms=[f['momentum_raw_rms'] for f in q['geometry']],
        refined_charts=sorted(set(x['chart'] for x in boxes)),
        max_fine_cfl=max((x['cfl'] for x in boxes),default=0.),
        max_fine_metric_correction=max((x['metric_correction'] for x in boxes),default=0.),
        layouts=len(set(json.dumps([q['box'] for q in x.get('refinement',[])]) for x in rows)) if boxes else 0,
        min_nodes_per_side=min(min(r['topology']['exterior_returns']) for r in rows),
        single_component=all(r['topology']['connected_components']==1 for r in rows))


def compare(rows,other):
    a,b=summary(rows),summary(other)
    if max(abs(a[k]-b[k]) for k in ('start','end'))>1.e-12:
        raise ValueError('different physical time intervals')
    result={}
    for k in ('impulse','heat'):
        u,v=np.array(a[k]),np.array(b[k])
        result[k]=dict(delta=(u-v).tolist(),
                       relative=[float(x/y-1.) if y else None for x,y in zip(u,v)])
    return result


def audit(folder):
    path=Path(folder)
    rows=records(path)
    out=summary(rows)
    stopped=path/'stopped.json'
    if stopped.exists():out['stop']=json.loads(stopped.read_text())
    samples=[(r['s']-r['ds'],i,q) for r in rows for i,q in enumerate(r.get('start_direction',[]))]
    if samples:
        for key,which in [('min_relative_metric',min),('max_contraction',max)]:
            t,i,q=which(samples,key=lambda v:v[2][key])
            out[key]=dict(s=t,chart=i,**q)
    out['settings']=json.loads((path/'anchor/manifest.json').read_text())['config']
    out['snapshots']=[]
    for file in sorted(path.glob('state_*/manifest.json')):
        data=json.loads(file.read_text())
        archive=file.parent/'fields.npz'
        with np.load(archive) as arrays:
            x=arrays['ring_X']
            lim=np.max(abs(x[...,:2]),axis=(0,1,2,3)).tolist()
        out['snapshots'].append(dict(s=data['s'],steps=data['steps'],span=lim,
            penetration=data.get('all_surface_depth'),bytes=archive.stat().st_size))
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--reference',type=Path)
    a=p.parse_args()
    obj=audit(a.folder)
    if a.reference:obj['comparison']=compare(records(a.folder),records(a.reference))
    print(json.dumps(obj,indent=2,allow_nan=False))
