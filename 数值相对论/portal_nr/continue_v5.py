"""Resume the paused full_03 experiment with the previous total wall budget.

With no options this only validates the launch inputs and prints the plan.
--run starts a fresh directory. Ctrl+C once seals the accepted prefix.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import sys
import numpy as np

HERE=Path(__file__).resolve().parent


def plan():
    logs=HERE/'logs'/'full_03'
    prior=json.loads((logs/'launch.json').read_text(encoding='utf-8-sig'))
    last=json.loads((logs/'run.log').read_text(encoding='utf-8-sig').splitlines()[-1])
    if last['last']!=1317 or last['stop']!='interrupt':raise ValueError('unexpected predecessor')
    remaining=prior['remaining_wall_s']-last['elapsed_s']
    if not 0<remaining<=86400:raise ValueError('no remaining wall time')
    run=Path(prior['archive'])
    checkpoint=run/f"checkpoint_{last['last']:012d}.npz"
    if checkpoint!=max(run.glob('checkpoint_*.npz')):raise ValueError('newer checkpoint exists')
    with np.load(checkpoint,allow_pickle=False) as f:
        meta=json.loads(f['__portal_checkpoint__'].tobytes())
        if not {'metric','material'}.issubset(f.files):raise ValueError('missing arrays')
    info=meta['info']
    c=info['clock']
    tau=c['tau']+(last['last']-c['step'])*info['spacing'][0]
    if meta['step']!=last['last'] or not math.isclose(tau,last['tau'],rel_tol=1.e-14):
        raise ValueError('wrong restart time')
    out=run.parent/'full_04'
    if out.exists():raise FileExistsError(f'already exists: {out}')
    free=shutil.disk_usage(run).free
    reserve=int(prior['reserve_bytes'])
    if free<=reserve:raise ValueError('disk reserve reached')
    args=['--resume',str(checkpoint),'--output',str(out),'--v5','--no-raw',
          '--until-limit','--warn-surface','--reserve-gb',str(reserve/1.e9),
          '--wall-seconds',str(remaining),'--check-every','8','--stride','3',
          '--checkpoint-every','32','--window','8','--tol','1e-8','--workers','4']
    return dict(step=meta['step'],tau=tau,available_bytes=free,reserve_bytes=reserve,
                remaining_wall_s=remaining,args=args)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true')
    parsed=parser.parse_args()
    launch=plan()
    print(json.dumps(launch,indent=2),flush=True)
    if parsed.run:
        import production
        sys.argv=[str(HERE/'production.py'),*launch['args']]
        production.main()
