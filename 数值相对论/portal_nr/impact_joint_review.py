"""Review completed joint intervals, with or without full event histories."""
import argparse
from pathlib import Path
import json
import numpy as np
if __package__:
    from . import impact_spatial_review as review,impact_elastic_sequence as sequence
else:
    import impact_spatial_review as review,impact_elastic_sequence as sequence


def read(folder):
    plan=json.loads((folder/'plan.json').read_text())
    rows=[json.loads(line) for line in (folder/'steps.jsonl').read_text().splitlines()]
    if not rows:raise ValueError('no completed intervals')
    s=plan['s']
    for row in rows:
        if row['s']<=s or abs(row['s']-s-row['ds'])>2.e-15:raise ValueError('gap in common clock')
        s=row['s']
    return plan,rows


def events(rows,index,phase):
    columns=[np.asarray(r['events'][index][phase],float).reshape(-1,5) for r in rows]
    data=np.concatenate(columns)
    if np.any(np.diff(data[:,0])<-1.e-16):raise ValueError('unordered events')
    return data


def summarize(folder):
    plan,rows=read(folder)
    out=dict(s=rows[-1]['s'],start=plan['s'],requested=plan['until'],
             intervals=len(rows),elapsed=sum(r['seconds'] for r in rows),patches={})
    for k,name in enumerate(('outer','central')):
        steps=[x for r in rows for x in r['native'][k]]
        stats=[r['children'][k] for r in rows]
        ex=[r['exchange'][k] for r in rows]
        impulses=np.sum([x['impulse'] for x in steps],axis=0)
        hits=np.sum([x.get('impact_events',[0,0]) for x in steps],axis=0)
        if 'events' in rows[0]:
            for sign in range(2):
                ev=events(rows,k,sign)
                if len(ev)!=hits[sign] or abs(ev[:,4].sum()-impulses[sign])>1.e-11*np.abs(ev[:,4]).sum():
                    raise ValueError('event history disagrees with the actual delivered impulse')
        elif 'event_moments' in rows[0]:
            for sign in range(2):
                records=[r['event_moments'][k][sign] for r in rows]
                if (sum(m['events'] for m in records)!=hits[sign] or
                    abs(sum(m['net_J'] for m in records)-impulses[sign])>1.e-11*sum(m['absolute_J'] for m in records)):
                    raise ValueError('contact moments disagree with the actual delivered impulse')
        out['patches'][name]=dict(t=stats[-1]['t'],steps=len(steps),events=hits.tolist(),
            prediction_calls=sum(x['predicted_calls'] for x in ex),
            min_step=min(x['dt'] for x in steps),
            J=impulses.tolist(),gap=min(x['gap'] for x in steps),
            impact_error=max(x.get('impact_energy_defect',0.) for x in steps),
            surface_peak=max(x['instant_face_speed'] for x in steps),
            max_relative_energy=max(abs(x) for c in stats for x in c['relative_energy']),
            guard_speed=max(x['matter_guard'] for x in stats),
            min_det=min(x['min_det'] for x in stats),incoming=max(x['incoming_end']for x in ex),
            boundary_prediction_error=max(x['prediction_jet_error']for x in ex),
            max_row_mismatch=max(x['density_mismatch'] for x in stats))
    out['max_unused']=max(max(f['unused_g'],f['unused_gt']) for r in rows for f in r['fields'])
    out['peak_time_derivative']=[max(r['fields'][i]['gt'] for r in rows) for i in range(4)]
    out['constraints']={k:max(r[a]['parent'][k] for a in ('left','right') for r in rows)
                        for k in rows[0]['right']['parent'] if 'constraint' in k}
    return out


def ledger(checkpoint):
    """Reconstruct both independent source rows. Never use this for a reset."""
    if __package__:from . import impact_bridge_coupled as cs
    else:import impact_bridge_coupled as cs
    meta=json.loads((checkpoint/'manifest.json').read_text())
    def metrics(e,h):
        return dict(peak=abs(e).max(axis=(0,1,2)).tolist(),
                    l2=float(np.linalg.norm(e,axis=3).max()),norm=float(np.linalg.norm(e)),
                    sum=(e.sum(axis=(0,1,2))*h**3).tolist())
    result=[]
    for i,sector in enumerate(meta['children']):
        path=checkpoint/f'child_{i}.npz'
        c=cs.impact_solver.Collision.load(path)
        if c.step!=sector['step'] or c.t!=sector['t'] or not sector['work']:
            raise ValueError('need matching material and work histories')
        w=cs.impact_work.Work(c,path)
        a,_,_,_,xx,x,_=cs._material(c,c.state[3])
        row=c.density(x,xx,a.dg)[...,0,:]
        M=c.state[4]
        err=row-M
        k=np.unravel_index(np.abs(err).argmax(),err.shape)[:3]
        corrected=row.copy()
        corrected[...,0]+=w.relocated
        h=c.mesh.dx
        result.append(dict(name='central' if c.mesh.tangent else 'outer',t=c.t,
                           point=c.xyz[k].tolist(),direct=metrics(row,h),conserved=metrics(M,h),
                           difference=metrics(err,h),contact_work_only=metrics(corrected-M,h),
                           relocated_peak=float(abs(w.relocated).max()),work=w.work.tolist(),
                           work_abs=w.absolute.tolist()))
    return result


def compare(a,b):
    pa,x=read(a)
    pb,y=read(b)
    if pa['s']!=pb['s'] or pa['s']>0.:raise ValueError('need common initial data')
    common_end=min(x[-1]['s'],y[-1]['s'])
    if common_end<=0.:raise ValueError('no common post-impact interval')
    ratio=x[-1]['children'][0]['t']/x[-1]['s']
    results={}
    for i,name in enumerate(('outer','central')):
        end=common_end*(1. if i else ratio)
        phases=[]
        for phase in (0,1):
            c,d=events(x,i,phase),events(y,i,phase)
            v=review.compare(c,d,end)
            z=[e[e[:,0].argsort(kind='stable')][:,[0,4]] for e in (c,d)]
            v['curve_relative']=sequence.difference(*z,end)['relative_L1']
            phases.append(v)
        results[name]=dict(t=end,phases=phases)
    return results


def replay(checkpoint,index,cfl,out):
    """Isolate material/contact errors at the original parent endpoints.

    Start from the exact incident state. Use the saved mesh and actual
    native times, never the final matter as the initial data. Only the
    dynamic metric and the exchange with the parent are absent.
    """
    if __package__:from . import impact_io
    else:import impact_io
    if not 0.<cfl<.35 or out.exists():raise ValueError('invalid CFL or occupied output')
    plan,rows=read(checkpoint.parent)
    cfg,t,step,_,_=impact_io.load(checkpoint/f'child_{index}.npz')
    m=impact_io.Mesh(**cfg['mesh'])
    if plan['s']!=0. or plan['sectors'][index]['step']!=0 or not m.normal_inertia:
        raise ValueError('need a first-contact run with inertial surface')
    times=[row['children'][index]['t'] for row in rows if row['children'][index]['t']<=t]
    if (not times or times[-1]!=t or rows[len(times)-1]['children'][index]['step']!=step
            or list(m.shape)!=plan['sectors'][index]['material']):
        raise ValueError('checkpoint and synchronized history disagree')
    result=review.run(m,times,cfl,out,pair=impact_io.pair_from(cfg),
                      observer=review.WorkEvents(cfg['origin'],cfg['shape'],m.dx))
    if 'failure' in result:raise ArithmeticError(result['failure'])
    return [review.compare(events(rows[:len(times)],index,j),np.asarray(a),t,projections=True)
            for j,a in enumerate(result['events'])]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',nargs='+',type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--compare',action='store_true')
    mode.add_argument('--ledger',action='store_true',help='read complete joint checkpoint directories')
    mode.add_argument('--replay',choices=('outer','central'),help='material only, at joint output times')
    p.add_argument('--cfl',type=float,default=.2)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.replay:
        if len(a.folder)!=1 or a.out is None:
            p.error('supply one checkpoint and a new --out file')
        print(json.dumps(replay(a.folder[0],int(a.replay=='central'),a.cfl,a.out),allow_nan=False))
        raise SystemExit(0)
    if a.ledger:report={str(s):ledger(s) for s in a.folder}
    else:report=dict(runs={s.name:summarize(s) for s in a.folder})
    if a.compare:report['adjacent']=[compare(x,y) for x,y in zip(a.folder,a.folder[1:])]
    body=json.dumps(report,allow_nan=False,indent=2)
    if a.out:
        with a.out.open('x') as f:f.write(body+'\n')
    else:print(body)
