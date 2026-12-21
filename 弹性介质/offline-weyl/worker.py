"""One independent CUDA process per job. HDF5 trajectory and atomic recoverable state."""
import json, os, sys, time, traceback, ctypes, msvcrt
from pathlib import Path

def write(path,info):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(info,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    for j in range(8):
        try:os.replace(tmp,path);return
        except PermissionError:
            if j==7:raise
            time.sleep(.03)

def ready(name):
    if not name:return
    import ctypes.wintypes as wt
    dll=ctypes.WinDLL('kernel32',use_last_error=True)
    dll.OpenEventW.restype=wt.HANDLE
    h=dll.OpenEventW(2,False,ctypes.c_wchar_p(name))
    if h:
        dll.SetEvent(wt.HANDLE(h));dll.CloseHandle(wt.HANDLE(h))

def run(folder,name,event='',*,n=48,limit_frames=300):
    if name=='steel' and (folder/'steel-handoff.h5').exists():
        from steel_continue import resume
        return resume(folder,event,limit_frames=limit_frames)
    start=time.perf_counter()
    status=folder/'progress.json'
    base=dict(pid=os.getpid(),name=name)
    def notify(phase,**info):
        data={**base,'phase':phase,'wall_s':time.perf_counter()-start,'last_update':time.time(),**info}
        write(status,data)
        return data
    notify('initializing')
    from solver import Solver,cp,FRONT,FPS,DURATION
    import h5py,numpy as np
    s=Solver(name,n)
    cfg=s.config
    per=cfg['substeps']
    base.update(dt=cfg['dt'],end_s=DURATION)
    path=folder/'simulation.h5'
    checkpoint=folder/'checkpoint.h5'
    recovering=checkpoint.exists()
    if recovering:
        with h5py.File(checkpoint,'r') as c:
            if json.loads(c.attrs['config'])!=cfg:raise ValueError('断点配置不同')
            for k,v in s.a.items():v.set(c[k][:])
            frame=int(c.attrs['frame'])
            within=int(c.attrs['within'])
    else:
        frame=-1;within=0
    write(folder/'config.json',cfg)
    f=h5py.File(path,'r+' if recovering else 'x')
    with f:
        if not recovering:
            f.attrs['config_json']=json.dumps(cfg,ensure_ascii=False)
            f.attrs['schema']=cfg['schema']
            f.attrs['frame']=-1
            f.attrs['columns']='q=(x,y,s,b) in g0. b=transported unit. p=gamma*v in local triad. g=lambda_A,t_A,dloglambda,tau_tail,step,tau,dt,tau_front. fields=J,von_Mises_Pa,damage,stored_J_m3,plastic_strain.'
            f.attrs['D4']='If D4, transform rows = representative index, swapXY, signX, signY. Reflect each tetrahedron by the 8 D4 maps and duplicate invariant cell fields.'
            f.create_dataset('reference',data=s.ref)
            f.create_dataset('tetrahedra',data=s.cells)
            f.create_dataset('representative_full_id',data=s.reps)
            if s.wedge:f.create_dataset('transform',data=s.transform)
            tr=f.create_group('trajectory')
            for key,shape,typ in [('t',(),'f8'),('g',(8,),'f8'),('q',(s.nn,4),'f8'),
                                  ('p',(s.nn,3),'f8'),('fields',(s.nt,5),'f4')]:
                tr.create_dataset(key,(0,)+shape,maxshape=(None,)+shape,chunks=(1,)+shape,dtype=typ)
        tr=f['trajectory']
        if recovering:
            for d in tr.values():d.resize(frame+1,axis=0)
            f.attrs['frame']=frame
        def saveframe(index):
            a=s.a
            for k,v in [('g',a['g'].get()),('q',a['q'].get()),('p',a['p'][:,:3].copy().get()),
                        ('fields',a['diag'].astype('f4').get()),('t',index/FPS)]:
                d=tr[k];d.resize(index+1,axis=0);d[index]=v
            f.attrs['frame']=index
            f.flush()
        def commit():
            cp.cuda.get_current_stream().synchronize()
            tmp=folder/'checkpoint.new.h5'
            with h5py.File(tmp,'w') as c:
                c.attrs['config']=json.dumps(cfg)
                c.attrs['frame']=frame
                c.attrs['within']=within
                for k,v in s.a.items():c.create_dataset(k,data=v.get())
            os.replace(tmp,checkpoint)
        if not recovering:
            for index in range(round(FRONT*FPS)+1):
                s.ballistic(index/FPS)
                saveframe(index)
                frame=index
            commit()
        last_notice=last_save=time.perf_counter()
        sent=False
        while frame<limit_frames:
            count=min(per-within,64 if name=='steel' else 16)
            try:
                s.advance(count)
            except ArithmeticError as exc:
                within=int(s.a['g'].get()[4])-(frame-round(FRONT*FPS))*per
                commit()
                data=notify('stopped',frame=frame,reason=str(exc),**s.summary())
                write(folder/'summary.json',data)
                f.attrs['status']='stopped'
                f.attrs['reason']=str(exc)
                return
            within+=count
            if within==per:
                within=0
                frame+=1
                # The integration uses a frame-aligned dt. Avoid accumulated clock roundoff.
                s.a['g'][5]=frame/FPS
                saveframe(frame)
            now=time.perf_counter()
            if not sent or now-last_notice>=1.0:
                data=notify('running',frame=frame,**s.summary())
                print(json.dumps(data,ensure_ascii=False),flush=True)
                if not sent:
                    ready(event)
                    sent=True
                last_notice=now
            if (within==0 and frame%30==0) or now-last_save>=90.:
                commit()
                last_save=now
        if frame%30!=0:commit()
        f.attrs['status']='complete'
        f.flush()
    data=notify('complete',frame=frame,**s.summary())
    write(folder/'summary.json',data)

def main():
    folder=Path(sys.argv[1]).resolve()
    name=sys.argv[2]
    event=sys.argv[3] if len(sys.argv)>3 else ''
    folder.mkdir(exist_ok=True,parents=True)
    with (folder/'job.lock').open('a+b') as lock:
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            ready(event)
            return
        try:
            if not (folder/'summary.json').exists():run(folder,name,event)
        except BaseException as exc:
            traceback.print_exc()
            path=folder/'progress.json'
            info=json.loads(path.read_text(encoding='utf8')) if path.exists() else {}
            write(path,dict(info,phase='error',reason=str(exc),last_update=time.time()))
            raise
        finally:ready(event)
if __name__=='__main__':main()
