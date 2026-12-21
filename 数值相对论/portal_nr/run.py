"""Coupled portal evolution, synchronous archive of every complete step.
Run with offline-rim/.venv/Scripts/python.exe portal_nr/run.py --help
"""
from pathlib import Path
from time import perf_counter
import argparse, json, sys, signal
import numpy as np
if __package__:
    from .solver import Config,Mesh,Solver,MODEL,cp
    from .io_nr import RunArchive,load_checkpoint
else:
    from solver import Config,Mesh,Solver,MODEL,cp
    from io_nr import RunArchive,load_checkpoint


def restart(path):
    step,info,state=load_checkpoint(path)
    if info['model']!=MODEL:raise ValueError('restart model is incompatible')
    c=Config(**info['config'])
    mesh=Mesh(c)
    if info['spacing']!=mesh.info['spacing'] or info['origin']!=mesh.info['origin']:
        raise ValueError('restart mesh or time step changed')
    return Solver(c,state,step)


def summary(frame,q):
    # A mode trace is taken from FP64, not from quantized reconstructions.
    a=frame[4,q.nx//2,q.ny//2]
    modes=abs(np.fft.rfft(a))/len(a)
    g=frame[:10]
    return dict(peak_delta_g=float(abs(g).max()),peak_dt_g=float(abs(frame[10:]).max()),
        center_gxx_modes=modes.tolist(),
        outer_peak=float(max(abs(g[:,[0,-1]]).max(),abs(g[:,:,[0,-1]]).max())),
        vacuum_xminus=float(abs(g[:,:q.ox-1]).max()),vacuum_xplus=float(abs(g[:,-q.ox+1:]).max()),
        vacuum_yminus=float(abs(g[:,:,:q.oy-1]).max()),vacuum_yplus=float(abs(g[:,:,-q.oy+1:]).max()))


def run(s,output,steps,*,check_every=32,stride=2,wall_seconds=None,request_stop=None,**kwargs):
    if steps<0 or check_every<1 or stride<1: raise ValueError('steps or diagnostics cadence')
    q=s.mesh
    info=dict(q.info,device=cp.cuda.runtime.getDeviceProperties(0)['name'].decode(),
              cupy=cp.__version__,numpy=np.__version__,driver=cp.cuda.runtime.driverGetVersion(),
              runtime=cp.cuda.runtime.runtimeGetVersion(),python=sys.version.split()[0],
              constraint_stride=stride,check_every=check_every)
    print(f'grid {q.shape} material {q.body} x2 dt={s.dt:.12g} device arrays {s.bytes_device/2**20:.1f} MiB',flush=True)
    timings=dict(evolve=0.,copy=0.,diagnostics=0.,archive=0.)
    metric_bytes=0
    first=s.step
    start=perf_counter()
    with RunArchive(output,info,first,steps,**kwargs) as store:
        frame=np.empty(s.U.shape)
        for i in range(steps+1):
            t=perf_counter()
            if i:s.evolve()
            t1=perf_counter()
            s.U.get(out=frame)
            t2=perf_counter()
            d=summary(frame,q)
            stop=(wall_seconds is not None and t2-start>=wall_seconds) or bool(request_stop and request_stop())
            check=i%check_every==0 or i==steps or (stop and (store.raw or s.step==getattr(store,'stop',None)))
            if check:
                d.update(s.diagnostics(frame,stride))
                m=s.M[:3].get()
                d['phase_distance']=float(np.max(np.abs(m[:,0]-m[:,1])))
                d['face_split_x']=float(abs(m[0,0,[0,-1]]-m[0,1,[0,-1]]).max())
                d['face_split_y']=float(abs(m[1,0,:,[0,-1]]-m[1,1,:,[0,-1]]).max())
                del m
            t3=perf_counter()
            row=store.push(s.step,frame,lambda:s.snapshot(frame),d,finish=stop)
            end=perf_counter()
            metric_bytes+=row.get('metric_bytes',0)
            for key,val in zip(timings,(t1-t,t2-t1,t3-t2,end-t3)):timings[key]+=val
            if check:
                print(f"step {s.step} tau={s.step*q.dt:.6g} |dg|={d['peak_delta_g']:.4g} "
                      f"G0-T0 rms={d['constraint_rms']:.3g} C rms={d['gauge_rms']:.3g} "
                      f"|B-I|={d['strain_frob']:.3g} outer={d['outer_peak']:.3g} "
                      f"committed={store.bytes/1e6:.2f} MB",flush=True)
            if s.step==store.last: break
    wall=perf_counter()-start
    steps=s.step-first
    out=dict(first=first,last=s.step,tau=s.step*q.dt,elapsed_s=wall,seconds=timings,
        metric_bytes=metric_bytes,archive_bytes=store.bytes,
        metric_bytes_per_site_step=metric_bytes/(steps*q.gn) if steps else None,
        coupled_Msite_s=steps*q.gn/1e6/wall,device_bytes=s.bytes_device)
    print(json.dumps(out,ensure_ascii=False),flush=True)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True,help='New or empty directory')
    p.add_argument('--resume',type=Path,help='Checkpoint .npz or previous output directory')
    p.add_argument('--steps',type=int,default=64,help='Number of additional full steps')
    p.add_argument('--wall-seconds',type=float,help='Finish at the next complete archive window after this time')
    fields=vars(Config())
    group=p.add_argument_group('Physics and grid (loaded from checkpoint on resume)')
    for k,v in fields.items():
        group.add_argument('--'+k.replace('_','-'),type=type(v),help=f'default {v}')
    p.add_argument('--window',type=int,help='Power of two, default 16 or previous run setting')
    p.add_argument('--checkpoint-every',type=int,default=512)
    p.add_argument('--check-every',type=int,default=32)
    p.add_argument('--stride',type=int,default=2,help='Sample every k-th point per axis for independent constraints')
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--tol',type=float,help='Metric tolerance, default 1e-7 or previous run setting')
    p.add_argument('--raw',action=argparse.BooleanOptionalAction,help='Save unquantized FP64 at every complete step')
    p.add_argument('--budget-gb',type=float,default=2200.)
    p.add_argument('--reserve-gb',type=float,default=1.)
    args=p.parse_args()
    # A shared restart instant must have the same endpoint quantization
    # unless the caller explicitly starts a different archival experiment.
    prev={}
    if args.resume:
        folder=args.resume if args.resume.is_dir() else args.resume.parent
        meta=folder/'run.json'
        if meta.is_file():prev=json.loads(meta.read_text(encoding='utf8'))
    if args.window is None:args.window=prev.get('window',16)
    if args.raw is None:args.raw=prev.get('raw',False)
    if args.tol is None:args.tol=prev['tol'][0] if prev.get('tol') else 1.e-7
    settings={k:getattr(args,k) for k in fields if getattr(args,k) is not None}
    if args.resume and settings:p.error('Use checkpoint physics and grid on resume')
    if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        p.error('Output must be a new or empty directory')
    s=restart(args.resume) if args.resume else Solver(Config(**settings))
    requested=[]
    def stop(signum,frame):
        if requested:raise KeyboardInterrupt
        requested.append(True)
        print('Stopping at the next archive boundary with a restart. Ctrl+C again to interrupt.',flush=True)
    if args.wall_seconds is not None and not 0.<args.wall_seconds<float('inf'):
        p.error('wall-seconds must be finite and positive')
    signal.signal(signal.SIGINT,stop)
    run(s,args.output,args.steps,check_every=args.check_every,stride=args.stride,window=args.window,
        request_stop=lambda:bool(requested),wall_seconds=args.wall_seconds,
        checkpoint_every=args.checkpoint_every,budget=int(1e9*args.budget_gb),reserve=int(1e9*args.reserve_gb),
        workers=args.workers,tol=args.tol,raw=args.raw,fingerprint=True)


if __name__=='__main__':main()
