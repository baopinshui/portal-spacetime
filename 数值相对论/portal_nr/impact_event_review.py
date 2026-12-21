"""Audit cumulative signed impact impulses over completed steps and restarts.

Never infer an impulse from a smooth endpoint force. If an early recording
lacks event times, keep the time bin unresolved and report its width and
both bounding states. Repeated steps superseded by a restart count once.
"""
import argparse
import json
from pathlib import Path
import numpy as np
if __package__:
    from . import impact_review as review
else:
    import impact_review as review


def _load(path):
    return json.loads(path.read_text(encoding='utf8'))


def history(*paths):
    previous=[]
    for folder in paths:
        initial=_load(folder/'initial.json')
        if not previous:
            previous=[dict(state=initial)]
        else:
            index=initial['step']-previous[0]['state']['step']
            if index<0 or index>=len(previous) or previous[index]['state']['t']!=initial['t']:
                raise ValueError('disconnected restart')
            previous=previous[:index+1]
        with (folder/'steps.jsonl').open(encoding='utf8') as f:
            for line in f:
                item=json.loads(line)
                row,advance=item['state'],item['advance']
                last=previous[-1]['state']
                if (row['step']!=last['step']+1 or row['t']<=last['t']
                    or abs(row['t']-last['t']-advance['dt'])>2.e-18):
                    raise ValueError('step or clock gap')
                if 'event_log' in advance:
                    j=np.zeros(2)
                    for time,sign,value in advance['event_log']:
                        if not last['t']-2.e-18<=time<=row['t']+2.e-18:
                            raise ValueError('impact outside step')
                        j[sign]+=value
                    if not np.allclose(j,advance['impulse'],rtol=1.e-11,atol=1.e-22):
                        raise ArithmeticError('recorded events disagree with transferred impulse')
                previous.append(item)
    return previous


def cumulative(rows,t):
    if t<rows[0]['state']['t'] or t>rows[-1]['state']['t']:raise ValueError('outside recorded time')
    q=np.zeros(2)
    for row in rows[1:]:
        a=row['advance']
        if row['state']['t']<=t:
            q+=a['impulse']
            continue
        if 'event_log' in a:
            for clock,j,J in a['event_log']:
                if clock<=t:q[j]+=J
        elif any(a.get('impact_events',(0,0))):
            return dict(clock=t,unresolved_width=a['dt'],left=q.tolist(),right=(q+a['impulse']).tolist())
        break
    return dict(clock=t,unresolved_width=0.,left=q.tolist(),right=q.tolist())


def summarize(*paths,clocks=()):
    rows=history(*paths)
    data=[row['advance'] for row in rows[1:]]
    q=[row['state'] for row in rows]
    t=q[-1]['t']
    metrics=dict(start=q[0]['t'],end=t,steps=len(data),
        counts=np.sum([a.get('impact_events',[0,0]) for a in data],0).tolist(),
        cumulative=cumulative(rows,t)['left'],samples=[cumulative(rows,x) for x in clocks],
        peak_speed=max(max(a['instant_face_speed'] for a in data),max(r['instant_face_speed'] for r in q)),
        min_det=min(r['min_det'] for r in q),peak_boundary=max(r['matter_guard'] for r in q),
        peak_phase_energy=np.max(np.abs([r['relative_energy'] for r in q]),axis=0).tolist(),
        min_gap=min(min(r['gap'] for r in q),min(a['gap'] for a in data)),
        energy_residual_over_impulse=max(a.get('impact_energy_defect',0.) for a in data))
    if (paths[-1]/'result.json').exists():
        metrics['last_interval']=review.measure(paths[-1])
        metrics['phase']=review.phase_report(paths[-1])
        if metrics['last_interval']['end']!=t:raise ValueError('last checkpoint clock mismatch')
    return metrics


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('paths',nargs='+',type=Path)
    p.add_argument('--at',type=float,nargs='+',default=[])
    opt=p.parse_args()
    print(json.dumps(summarize(*opt.paths,clocks=opt.at),indent=1,allow_nan=False))
