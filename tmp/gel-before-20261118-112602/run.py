"""Default is a read-only plan. Formal evolution requires --run explicitly."""
from pathlib import Path
import argparse,json,os,time,sys,shutil
from model import HERE,load_config,validate,plan,fingerprint

class NumericalStop(Exception):
    def __init__(self,reason,attempted_time,attempted_step):
        super().__init__(reason)
        self.detail=dict(reason=reason,attempted_time=attempted_time,attempted_step=attempted_step)

def checked_step(s,dt,initial_energy):
    s.save_valid_state()
    attempted_time=s.time+dt;attempted_step=s.steps+1
    try:
        s.step(dt)
        return s.audit_step(initial_energy)
    except RuntimeError as exc:
        # Restore exactly once for output. Never retry or advance the failed state.
        s.restore_valid_state()
        raise NumericalStop(str(exc),attempted_time,attempted_step) from exc

def write_json(path,value):
    path=Path(path);tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8');os.replace(tmp,path)

def run_one(c,name,root,resume):
    from backend import Solver
    from storage import Results
    dest=root/name;dest.mkdir(parents=True,exist_ok=True);lock=dest/'run.lock'
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:raise RuntimeError(f'Run lock exists: {lock}; inspect the owning process before removing it')
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    out=None;started=time.perf_counter();status='initializing'
    try:
        p=plan(c,name)
        if not resume and (dest/'simulation.h5').exists():raise FileExistsError('Existing results: use --resume or another --output')
        free=shutil.disk_usage(dest).free
        estimate=(p['trajectory_uncompressed_GB']+p['state_checkpoint_GB']*(c['solver']['duration']/c['solver']['checkpoint_seconds']+1))*1e9
        if not resume and free<estimate*1.1:raise RuntimeError(f'Insufficient disk space for conservative estimate {estimate/1e9:.1f} GB')
        write_json(dest/'config.json',c);write_json(dest/'plan.json',p)
        write_json(dest/'status.json',dict(status='initializing',material=name,t=0,end=c['solver']['duration'],wall_seconds=0))
        s=Solver(c,name);out=Results(dest/'simulation.h5',s,resume)
        fps=c['solver']['fps'];dt=p['dt_seconds'];total=round(c['solver']['duration']*fps)
        checkpoint_frames=max(1,round(c['solver']['checkpoint_seconds']*fps))
        diagnostic_frames=max(1,round(c['solver']['diagnostic_seconds']*fps))
        if not resume:
            initial=s.stats()
            if initial['elastic_J']>1e-8 or initial['damage_max']!=0:
                raise RuntimeError('The prescribed stress-free initial state failed validation')
            frame=out.frame();out.checkpoint(frame)
        first=s.steps//p['steps_per_frame']+1
        max_error=0.;last_log=0;last_print=0;cutoff=None;status='complete'
        from settling import Settling
        settling=Settling(c['settling'],out.initial_energy) if 'settling' in c else None
        if settling:status='time_limit_unsettled'
        initial_steps=s.steps
        with (dest/'diagnostics.jsonl').open('a',encoding='utf8') as logs:
            for frame in range(first,total+1):
                try:
                    while s.steps<frame*p['steps_per_frame']:
                        max_error=max(max_error,checked_step(s,dt,out.initial_energy))
                        now=time.perf_counter()
                        if now-last_log>2:
                            if (root/'STOP').exists() or (dest/'STOP').exists():
                                saved=out.frame();out.checkpoint(saved)
                                raise InterruptedError('Stop requested; last validated step checkpoint saved')
                            elapsed=now-started;done=s.steps-initial_steps
                            row=dict(status='running',material=name,t=s.time,end=c['solver']['duration'],steps=s.steps,
                                wall_seconds=elapsed,max_relative_energy_error=max_error,
                                remaining_wall_seconds=(p['total_steps']-s.steps)*elapsed/max(done,1))
                            write_json(dest/'status.json',row)
                            if now-last_print>20:
                                print(json.dumps(row),flush=True);last_print=now
                            last_log=now
                except NumericalStop as exc:
                    cutoff=exc.detail;status='truncated_numerical'
                    break
                s.time=frame/fps
                row=s.stats();error=abs(row['total_J']-out.initial_energy)/max(abs(out.initial_energy),1e-30)
                max_error=max(max_error,error);row['relative_energy_error']=error
                saved=out.frame();is_settled=False
                if frame%diagnostic_frames==0:
                    if settling:
                        row.update(s.settling_observables());is_settled=settling.observe(row)
                    logs.write(json.dumps(row)+'\n');logs.flush()
                if frame%checkpoint_frames==0 or frame==total:out.checkpoint(saved)
                if is_settled:
                    status='settled';break
            if abs(float(out.f['trajectory/time'][-1])-s.time)>dt*.01:out.frame()
            result=s.stats()|dict(status='complete',max_relative_energy_error=max_error,wall_seconds=time.perf_counter()-started)
            result.update(status=status,initial_mode=c['body'].get('initial_mode','normal_face'),
                end_requested=c['solver']['duration'],settled=status=='settled',cutoff=cutoff)
            out.finish(result)
            write_json(dest/'summary.json',result);write_json(dest/'status.json',result);print(json.dumps(result),flush=True)
            return result
    except BaseException as exc:
        write_json(dest/'status.json',dict(status='paused' if isinstance(exc,(KeyboardInterrupt,InterruptedError)) else 'failed',
            error=str(exc),wall_seconds=time.perf_counter()-started,resume='last committed HDF5 checkpoint only'))
        raise
    finally:
        if out is not None:out.close()
        lock.unlink(missing_ok=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config',type=Path,default=HERE/'config.json')
    ap.add_argument('--material',choices=['gel','steel','both'],default='both')
    ap.add_argument('--run',action='store_true',help='explicitly start the formal experiment')
    ap.add_argument('--resume',action='store_true')
    ap.add_argument('--output',type=Path,default=HERE/'results')
    args=ap.parse_args();c=load_config(args.config);names=['gel','steel'] if args.material=='both' else [args.material]
    if not args.run:
        print(json.dumps(dict(status='prepared_not_running',plans=[plan(c,n) for n in names]),ensure_ascii=False,indent=2));return
    readiness=HERE/'verification.json'
    if not readiness.exists():raise RuntimeError('Run verify.py first')
    report=json.loads(readiness.read_text(encoding='utf8'))
    if report.get('status')!='passed':raise RuntimeError('Verification has not passed; run verify.py')
    if report.get('default_config_fingerprint')!=fingerprint(load_config()):raise RuntimeError('Default configuration changed since verification')
    for name in names:
        path=args.output/name/'simulation.h5'
        if args.resume and path.exists():
            import h5py
            with h5py.File(path,'r') as f:
                if bool(f.attrs.get('complete',False)):
                    if f.attrs['config_fingerprint']!=fingerprint(c):raise ValueError('Completed result config differs')
                    print(f'{name}: already complete');continue
        run_one(c,name,args.output,args.resume and path.exists())

if __name__=='__main__':main()
