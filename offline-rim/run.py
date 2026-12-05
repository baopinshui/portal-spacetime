"""Default is a read-only plan. Formal evolution requires --run explicitly."""
from pathlib import Path
import argparse,json,os,time,sys,shutil,math
from model import HERE,RIM_TIME_LIMIT_S,load_config,validate,production_plan, fingerprint

class NumericalStop(Exception):
    def __init__(self,reason,attempted_time,attempted_step):
        super().__init__(reason)
        self.detail=dict(reason=reason,attempted_time=attempted_time,attempted_step=attempted_step)

def checked_step(s,dt,initial_energy):
    if hasattr(s,'step_checked'):
        try:return s.step_checked(dt,initial_energy)
        except RuntimeError as exc:raise NumericalStop(str(exc),getattr(exc,'attempted_time',s.time+dt),s.steps+1) from exc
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

def run_one(c,name,root,resume,gel_mode='fast',queue_stop=None,on_progress=None):
    from backend import Solver
    from storage import Results
    limit=c['solver'].get('time_limit_seconds',RIM_TIME_LIMIT_S)
    if c['solver']['duration']>limit:
        c=c|{'solver':c['solver']|{'duration':limit}}
    dest=root/name;dest.mkdir(parents=True,exist_ok=True);lock=dest/'run.lock'
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:raise RuntimeError(f'Run lock exists: {lock}; inspect the owning process before removing it')
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    out=None;started=time.perf_counter();status='initializing'
    try:
        p=production_plan(c,name,gel_mode)
        if not resume and (dest/'simulation.h5').exists():raise FileExistsError('Existing results: use --resume or another --output')
        free=shutil.disk_usage(dest).free
        estimate=(p['trajectory_uncompressed_GB']+p['state_checkpoint_GB']*(math.ceil(c['solver']['duration']/c['solver']['checkpoint_seconds'])+2))*1e9
        if not resume and free<estimate*1.1:raise RuntimeError(f'Insufficient disk space for conservative estimate {estimate/1e9:.1f} GB')
        write_json(dest/'status.json',dict(status='initializing',material=name,t=0,end=c['solver']['duration'],wall_seconds=0))
        if name=='steel':
            from implicit_steel import ImplicitSteel
            s=ImplicitSteel(c)
        else:s=Solver(c,name,cache_contact=(gel_mode=='fast'))
        out=Results(dest/'simulation.h5',s,resume)
        write_json(dest/'config.json',c);write_json(dest/'plan.json',p)
        out.f.attrs['last_integration_mode']=p['integration_mode']
        out.f.attrs['last_nominal_dt_s']=p['dt_seconds']
        fps=c['solver']['fps'];dt=p['dt_seconds'];total=round(c['solver']['duration']*fps)
        checkpoint_frames=max(1,round(c['solver']['checkpoint_seconds']*fps))
        diagnostic_frames=max(1,round(c['solver']['diagnostic_seconds']*fps))
        coast_until=getattr(s,'coast_end',0.)
        if not resume:
            initial=s.stats()
            if initial['elastic_J']>1e-8 or initial['damage_max']!=0:
                raise RuntimeError('The prescribed stress-free initial state failed validation')
            frame=out.frame();out.checkpoint(frame)
            if name=='gel' and gel_mode=='fast' and initial['contact_J']==0.:
                # Every supplied preset translates rigidly on one intrinsic flat patch
                # until its leading face reaches the rim. Coordinate W is constant
                # during this translation, including for the radial throat preset.
                coast_until=c['body']['front_clearance']/c['body']['speed']
        first=math.floor(s.time*fps+1e-9)+1
        expected_passage_end=(c['body']['front_clearance']+c['body']['side'])/c['body']['speed']
        max_error=0.;last_log=0;last_print=0;cutoff=None;status='complete'
        from settling import Settling
        settling=Settling(c['settling'],out.initial_energy) if 'settling' in c else None
        if settling:status='time_limit_unsettled'
        start_time=None
        log_path=dest/'diagnostics.jsonl'
        if settling and resume and log_path.exists():
            samples={}
            for line in log_path.read_text(encoding='utf8').splitlines():
                row=json.loads(line)
                if row['t']<=s.time and 'nodes_in_curved_rim' in row:samples[row['t']]=row
            for t in sorted(samples):settling.observe(samples[t])
        with log_path.open('a',encoding='utf8') as logs:
            for frame in range(first,total+1):
                try:
                    target=frame/fps
                    if target<=coast_until or (name=='steel' and s.time<coast_until):
                        if name=='steel':s.coast(min(target,coast_until))
                        else:
                            s.save_valid_state()
                            try:
                                s.arr['q']+=(target-s.time)*s.arr['v']
                                s.forces(0.,False);s.time=target;s.steps+=1
                                max_error=max(max_error,s.audit_step(out.initial_energy))
                            except RuntimeError as exc:
                                attempted=s.last_valid_clock[1]+1;s.restore_valid_state()
                                raise NumericalStop(str(exc),target,attempted) from exc
                        if (root/'STOP').exists() or (dest/'STOP').exists() or (queue_stop and queue_stop.exists()):
                            saved=out.frame();out.checkpoint(saved)
                            raise InterruptedError('Stop requested; analytic free-flight checkpoint saved')
                    # A legacy checkpoint may lie between ticks of the new grid.
                    # Integrate the remaining physical time exactly, using equal steps.
                    remaining=target-s.time
                    step_limit=dt
                    if remaining>0 and p['rim_dt_seconds']<dt and (s.time<expected_passage_end or s.occupies_rim()):
                        step_limit=p['rim_dt_seconds']
                    count=max(0,math.ceil(remaining/step_limit-1e-8))
                    for _ in range(count):
                        if start_time is None:
                            start_time=s.time;integration_started=time.perf_counter()
                        max_error=max(max_error,checked_step(s,remaining/count,out.initial_energy))
                        now=time.perf_counter()
                        if now-last_log>2:
                            if (root/'STOP').exists() or (dest/'STOP').exists() or (queue_stop and queue_stop.exists()):
                                saved=out.frame();out.checkpoint(saved)
                                raise InterruptedError('Stop requested; last validated step checkpoint saved')
                            elapsed=now-started
                            row=dict(status='running',material=name,t=s.time,end=c['solver']['duration'],steps=s.steps,
                                wall_seconds=elapsed,max_relative_energy_error=max_error,
                                remaining_wall_seconds=(c['solver']['duration']-s.time)*(now-integration_started)/max(s.time-start_time,1e-12))
                            if name=='steel':
                                row.update(implicit_iterations=s.iterations,implicit_residual_m=s.residual,substeps_last_interval=s.subcycles)
                            write_json(dest/'status.json',row)
                            if on_progress is not None:on_progress(out)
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
            if s.time>float(out.f['trajectory/time'][-1])+1e-13*max(1.,s.time):out.frame()
            result=s.stats()|dict(status='complete',max_relative_energy_error=max_error,wall_seconds=time.perf_counter()-started)
            result.update(status=status,initial_mode=c['body'].get('initial_mode','normal_face'),
                end_requested=c['solver']['duration'],settled=status=='settled',cutoff=cutoff)
            out.finish(result)
            write_json(dest/'summary.json',result);write_json(dest/'status.json',result);print(json.dumps(result),flush=True)
            return result
    except BaseException as exc:
        write_json(dest/'status.json',dict(status='paused' if isinstance(exc,(KeyboardInterrupt,InterruptedError)) else 'failed',
            t=out.solver.time if out is not None else 0.,error=str(exc),wall_seconds=time.perf_counter()-started,resume='last committed HDF5 checkpoint only'))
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
    ap.add_argument('--gel-mode',choices=['fast','reference'],default='fast')
    ap.add_argument('--output',type=Path,default=HERE/'results')
    args=ap.parse_args();c=load_config(args.config);names=['gel','steel'] if args.material=='both' else [args.material]
    if not args.run:
        print(json.dumps(dict(status='prepared_not_running',plans=[production_plan(c,n,args.gel_mode) for n in names]),ensure_ascii=False,indent=2));return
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
        run_one(c,name,args.output,args.resume and path.exists(),args.gel_mode)

if __name__=='__main__':main()
