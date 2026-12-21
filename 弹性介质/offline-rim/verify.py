"""Run only bounded validation; never run the production scenarios."""
import json,subprocess,sys,time,platform
from pathlib import Path
from model import HERE,load_config,fingerprint,source_hashes,production_plan
from run import write_json

def main():
    started=time.perf_counter();report=dict(status='running',formal_run_started=False)
    write_json(HERE/'verification.json',report)
    subprocess.run([str(HERE/'build-cpu.cmd')],cwd=HERE,check=True)
    metric=subprocess.run(['node',str(HERE/'check-new-metric.cjs')],cwd=HERE,check=True,capture_output=True,text=True)
    report['new_metric_reference']=json.loads(metric.stdout)
    tests=subprocess.run([sys.executable,'-m','pytest','tests','-q'],cwd=HERE,capture_output=True,text=True)
    (HERE/'verification-tests.txt').write_text(tests.stdout+'\n'+tests.stderr,encoding='utf8')
    print(tests.stdout,flush=True)
    if tests.returncode:
        report.update(status='failed',returncode=tests.returncode);write_json(HERE/'verification.json',report);raise SystemExit(tests.returncode)
    from implicit_steel import cp,ImplicitSteel
    cfg=load_config();report['gpu']=cp.cuda.runtime.getDeviceProperties(0)['name'].decode()
    # Full-sized initial state only: validates allocations and initial energy, zero time steps.
    print('Checking full-size steel initialization (no evolution)',flush=True)
    s=ImplicitSteel(cfg);row=s.stats()
    if row['steps']!=0 or row['t']!=0 or row['damage_max']!=0 or row['elastic_J']>1e-8:
        raise RuntimeError('Full-size rest state failed')
    report['full_size_initialization']=row|dict(nodes=s.nn,tetrahedra=s.nt,edges=s.ne,
        device_allocated_bytes=int(cp.get_default_memory_pool().used_bytes()))
    report['plans']=[production_plan(cfg,n) for n in ['gel','steel']]
    report.update(status='passed',sources=source_hashes(),default_config_fingerprint=fingerprint(cfg),
        python=sys.version,wall_seconds=time.perf_counter()-started,formal_run_started=False)
    write_json(HERE/'verification.json',report)
    print(json.dumps(dict(status='passed',formal_run_started=False,seconds=report['wall_seconds'])),flush=True)

if __name__=='__main__':main()
