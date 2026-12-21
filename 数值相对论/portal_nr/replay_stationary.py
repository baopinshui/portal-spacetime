"""Replay a saved v17 window in memory and check the live output against it.

The source is read-only. The first step includes JIT/kernel startup. Use a
window containing at least two steps to compare warm times.
"""
import argparse
import json
from pathlib import Path
from time import perf_counter
import numpy as np

if __package__:
    from . import launch_stationary as io
else:
    import launch_stationary as io


def _read(path):
    return json.loads(path.read_text(encoding='utf8'))


def check(run,root):
    d=root/f'state_{run.steps:09d}'
    meta=_read(d/'manifest.json')
    memory=json.loads(json.dumps(run.memory,allow_nan=False))
    status=dict(time=meta['s']==run.s,step=meta['steps']==run.steps,
                memory=meta['memory']==memory,
                support=meta.get('support')==np.flatnonzero(run.graph.deep).tolist())
    fields={}
    with np.load(d/'fields.npz',allow_pickle=False) as expected:
        for k,y in io._arrays(run):
            x=expected[k]
            if x.shape!=y.shape or x.dtype!=y.dtype or not np.isfinite(y).all():
                raise ValueError(f'invalid array {k} at {run.steps}')
            fields[k]=dict(max_abs=float(abs(x-y).max(initial=0.)),
                           bit_equal=x.tobytes()==y.tobytes())
        status['schema']=set(expected.files)==set(fields)
    status['values']=all(f['bit_equal'] for f in fields.values())
    return dict(valid=all(status.values()),checks=status,fields=fields)


def replay(path,count):
    if count<1:raise ValueError('expected positive step count')
    root=path.parent
    cfg=_read(root/'plan.json')
    start=_read(path/'manifest.json')['steps']
    expected={}
    with (root/'steps.jsonl').open(encoding='utf8') as f:
        for line in f:
            q=json.loads(line)
            if q['steps']>start:expected[q['steps']]=q
            if q['steps']>=start+count:break
    if len(expected)!=count or not (root/f'state_{start+count:09d}'/'manifest.json').exists():
        raise ValueError('window must end at a published checkpoint')
    t=perf_counter()
    run=io.load(path)
    result=dict(source=str(path),load_seconds=perf_counter()-t,steps=[],states={},valid=True)
    # Early pilot logs stored this operator only in the immutable anchor.
    # load() validates the name and reconstructs the multiplier from it.
    legacy=cfg['config'].get('diagnostic_only')
    if legacy:result['operator_from_anchor']=legacy
    print('loaded',run.steps,run.s,flush=True)
    for i in range(start+1,start+count+1):
        q=expected[i]
        if legacy and 'exterior_fourth' not in q:q['exterior_fourth']=run.config['exterior_fourth']
        t=perf_counter()
        row=run.advance(min(cfg['requested_max_ds'],cfg['until']-run.s),cfg['cfl'])
        elapsed=perf_counter()-t
        row=json.loads(json.dumps(row,allow_nan=False))
        keys=sorted(k for k in set(q)|set(row) if k!='seconds' and row.get(k)!=q.get(k))
        result['steps'].append(dict(step=i,s=run.s,seconds=elapsed,previous_seconds=q['seconds'],
                                    differing_diagnostics=keys))
        result['valid'] &= not keys
        print(i,run.s,round(elapsed,3),'previous',round(q['seconds'],3),'differences',keys,flush=True)
        if (root/f'state_{i:09d}'/'manifest.json').exists():
            record=check(run,root)
            result['valid'] &= record['valid']
            result['states'][str(i)]=record
            print('checkpoint',i,record['checks'],'bytewise',
                  all(v['bit_equal'] for v in record['fields'].values()),flush=True)
    result['atlas_gpu']=hasattr(run,'device_atlas')
    result['material_gpu']=getattr(run.solid,'device',None) is not None
    if count>1:
        a,b=[sum(x[k] for x in result['steps'][1:])/(count-1) for k in ('previous_seconds','seconds')]
        result['warm']=dict(previous=a,current=b,speedup=a/b)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('state',type=Path)
    p.add_argument('--steps',type=int,required=True)
    p.add_argument('--report',type=Path,required=True)
    a=p.parse_args()
    if a.report.exists():p.error('choose a new report')
    report=replay(a.state,a.steps)
    io._write(a.report,report)
    print(report.get('warm'),flush=True)
    if not report['valid']:raise SystemExit('replay mismatch')
