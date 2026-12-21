"""Bounded CPU experiments only. Not a launcher for the 64^3 steel production job."""
import argparse,hashlib,json,os,time
from pathlib import Path
import numpy as np
from backend import Body
from implicit import Integrator

HERE=Path(__file__).resolve().parent
SCHEMA='steel-intrinsic-fem-multiplicative-j2-alpha-reference-1'

def hashes():
    files=list(HERE.glob('*.py'))+list(HERE.glob('*.h'))+list(HERE.glob('*.cpp'))
    files += [HERE.parent/'offline-rim'/name for name in ['core.h','model.py','initial.py']]
    files.append(HERE/'steel_reference.dll')
    return {str(p.relative_to(HERE.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}

def save(path,i,source):
    b=i.body
    metadata=dict(schema=SCHEMA,config=b.config,dt=i.dt,rho=i.rho,tolerance=i.tolerance,max_newton=i.max_newton,
        time=i.time,steps=i.steps,initial_total=i.initial_total,numeric_defect=i.numeric_defect,source=source,damage=b.damage)
    temporary=path.with_suffix('.tmp')
    with temporary.open('wb') as f:
        np.savez(f,metadata=json.dumps(metadata),q=b.q,v=b.v,state=b.state,
            physical=i.physical,algorithmic=i.algorithmic,reference=b.reference,weights=b.weights,mass=b.mass)
    os.replace(temporary,path)

def restore(path):
    with np.load(path,allow_pickle=False) as f:
        meta=json.loads(str(f['metadata']))
        if meta['schema']!=SCHEMA:raise ValueError('Checkpoint schema differs')
        b=Body(meta['config']);b.q=f['q'].copy();b.v=f['v'].copy();b.state=f['state'].copy();b.damage=meta['damage']
        b.reference=f['reference'].copy();b.weights=f['weights'].copy();b.mass=f['mass'].copy()
        # Do not reinitialize accelerations/constraints from a discrete endpoint.
        i=Integrator.__new__(Integrator);i.body=b;i.dt=meta['dt'];i.rho=meta['rho']
        from implicit import parameters
        i.coefficients=parameters(i.rho);i.tolerance=meta['tolerance'];i.max_newton=meta['max_newton'];i.precondition=True
        i.physical=f['physical'].copy();i.algorithmic=f['algorithmic'].copy();i.time=meta['time'];i.steps=meta['steps']
        i.initial_total=meta['initial_total'];i.numeric_defect=meta['numeric_defect'];i.last=b.trial(b.q,b.state)
    return i

def status(path,payload):
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding='utf-8');os.replace(temporary,path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path);p.add_argument('--resume',type=Path)
    p.add_argument('--dt',type=float);p.add_argument('--rho',type=float,default=.8)
    p.add_argument('--steps',type=int,required=True,help='Additional fixed steps, no retries')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.steps<1:p.error('steps must be positive')
    if a.resume:
        if a.config is not None or a.dt is not None:p.error('resume preserves checkpoint settings')
        i=restore(a.resume)
    else:
        if a.config is None or a.dt is None:p.error('config and dt required')
        c=json.loads(a.config.read_text(encoding='utf-8-sig'));i=Integrator(Body(c),a.dt,rho=a.rho)
    a.output.mkdir(parents=True,exist_ok=True)
    checkpoint=a.output/'checkpoint.npz'
    if checkpoint.exists() and (not a.resume or a.resume.resolve()!=checkpoint.resolve()):raise ValueError('Output already contains a checkpoint')
    source=hashes();save(checkpoint,i,source);started=time.perf_counter()
    payload=dict(schema=SCHEMA,mode='CPU research reference',production_ready=False,pid=os.getpid(),state='running',time_s=i.time)
    status(a.output/'status.json',payload)
    try:
        with (a.output/'history.jsonl').open('a',encoding='utf-8') as log:
            for k in range(a.steps):
                r=i.step();log.write(json.dumps(r)+'\n');log.flush()
                if (k+1)%10==0:save(checkpoint,i,source)
                payload.update(state='running',time_s=i.time,steps=i.steps,wall_s=time.perf_counter()-started,diagnostic=r)
                status(a.output/'status.json',payload)
                if (a.output/'STOP').exists():payload['state']='stopped';break
            else:payload['state']='completed'
    except Exception as error:
        payload.update(state='failed_last_valid_saved',error_type=type(error).__name__,error=str(error)[:300])
    finally:
        save(checkpoint,i,source);payload.update(time_s=i.time,steps=i.steps);status(a.output/'status.json',payload)
    print(json.dumps(payload,indent=2,ensure_ascii=False))
    return 1 if payload['state']=='failed_last_valid_saved' else 0

if __name__=='__main__':raise SystemExit(main())
