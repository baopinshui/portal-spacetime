"""Verify the low-error v9 restart. Only --start begins a formal calculation."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zlib

import numpy as np

here=Path(__file__).resolve().parent
data=Path('E:/portal_nr')
logs=here/'logs'
ready=logs/'v9'/'ready'
source=ready/'source'
parent='full_06'
step=630
checkpoint=data/parent/f'checkpoint_{step:012d}.npz'
run='full_17'
out=data/run
log=logs/run
reserve=200<<30
settings=['--v9','--face-batch','16','--rim-planes','48','--project-every','0',
          '--pipeline','--no-raw','--warn-surface','--reserve-gb',str(reserve/1e9),
          '--stride','3','--checkpoint-every','32','--window','8','--tol','1e-8',
          '--workers','4','--lapse-driver','2','1.6','--gravity-cfl','.40',
          '--volume-jump','.2','--constraint-gain','.30','--gh-damping','3',
          '--ko-strength','.20','--h-restore','.40','--adm-filter','0',
          '--quality-limit','.05','--check-every','8','--until-limit','--no-wall-limit']

def plan():
    if out.exists() or log.exists():
        raise FileExistsError('full_17 already exists; preserve this branch')
    if not (source/'production.py').is_file():raise FileNotFoundError(source)
    if shutil.disk_usage(data).free < reserve+10*(1<<30):
        raise OSError('insufficient free space above 200 GiB reserve for the first batch')
    with np.load(checkpoint,allow_pickle=False) as z:
        meta=json.loads(z['__portal_checkpoint__'].tobytes())
        f=meta['info']
        tau=f['times'][-1]
        if (meta['step']!=step or f['restart_phase']!='synchronized' or
            f.get('adm_transfer') or f['rim']['total']!=[0,0] or
            f['config']['a_m']!=.3 or f['config']['radius_m']!=2. or
            f['config']['nz']!=128 or abs(tau*f['h_m']-.673797431699841)>1.e-12):
            raise ValueError('unexpected branch point')
        crc={}
        for key in ('metric','material','exterior'):
            a=z[key]
            if a.dtype!=np.float64 or not np.isfinite(a).all():raise ValueError(key)
            crc[key]=zlib.crc32(a)
            del a
    args=['-X','utf8','-u',str(log/'source'/'production.py'),'--resume',str(checkpoint),
          '--output',str(out),'--stop-file',str(log/'stop.request'),*settings]
    return dict(cwd=str(here.parent),python=sys.executable,version='v9',predecessor=parent,
        archive=str(out),previous_archive=str(data/parent),previous_stdout=str(logs/parent/'run.log'),
        stdout=str(log/'run.log'),stderr=str(log/'error.log'),resume=str(checkpoint),arguments=args,
        initial_step=step,initial_tau=tau,initial_t=tau*f['h_m'],initial_metric_crc32=crc['metric'],
        parent_checksums=crc,radius_m=2.,a_m=.3,h_m=f['h_m'],c=1,until_limit=True,
        target_t=None,target_tau=None,total_wall_s=None,deadline=None,pipeline=True,
        reserve_bytes=reserve,quality_limit=.05,rim_planes=48,face_batch=16,
        label_charge=dict(reference_step=0,normalization='per-phase initial L1',
                          derivative_orders=[4,2],diagnostic_only=True),
        gravity_cfl=.40,project_every=0,lapse_driver=[2.,1.6],
        continuous=dict(version=2,gain=.3,damping=3.,ko=.2,restore=.4,shear=True,
                        filter=0.,component_join_step=step))

def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--start',action='store_true',help='create full_17 and start the solver')
    a=parser.parse_args()
    p=plan()
    env=dict(os.environ,NUMBA_NUM_THREADS='6',OPENBLAS_NUM_THREADS='1')
    subprocess.run([sys.executable,'-X','utf8',str(source/'production.py'),'--help'],
                   stdout=subprocess.DEVNULL,env=env,check=True)
    if not a.start:
        print(json.dumps(p,ensure_ascii=False,indent=2))
        return
    log.mkdir()
    shutil.copytree(source,log/'source',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ready/'tests',log/'tests',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(here/'monitor.ps1',log/'monitor.ps1')
    with open(p['stdout'],'xb') as stdout,open(p['stderr'],'xb') as stderr:
        now=datetime.now().astimezone().isoformat()
        child=subprocess.Popen([sys.executable,*p['arguments']],cwd=p['cwd'],env=env,
                               stdout=stdout,stderr=stderr,
                               creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    p.update(launch_time=now,origin_time=now,solver_start=now,launcher_pid=child.pid)
    for name in ('launch.json','resume.json'):
        (log/name).write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf8')
    print(f'PID {child.pid}, {p["stdout"]}',flush=True)

if __name__=='__main__':main()
