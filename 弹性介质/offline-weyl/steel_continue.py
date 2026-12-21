"""Continue the existing Weyl steel trajectory, preserving the explicit prefix."""
import json, os, time
from pathlib import Path
import h5py
import numpy as np
from implicit_steel_weyl import Steel, cp, METHOD, PER, DT, FPS
from worker import write,ready

def checkpoint(folder,s,within,wall):
    tmp=folder/'checkpoint.new.h5'
    with h5py.File(tmp,'w') as f:
        f.attrs.update(config=json.dumps(s.config),frame=s.frame,within=within,subcycles=s.subcycles,wall_s=wall,
                       min_drift_J=s.min_drift,peak_contact_phase=s.peak_phase)
        for k,v in s.a.items():f.create_dataset(k,data=v.get())
        f.create_dataset('algorithmic',data=s.alg.get())
    for j in range(8):
        try:os.replace(tmp,folder/'checkpoint.h5');return
        except PermissionError:
            if j==7:raise
            time.sleep(.03)

def restore(folder):
    path=folder/'checkpoint.h5'
    with h5py.File(path,'r') as h:
        method=json.loads(h.attrs['config']).get('integrator')
        if method and method!=METHOD:raise ValueError('Cannot continue an obsolete steel integrator')
        implicit=method==METHOD
        t=float(h['g'][5])
        wall=float(h.attrs.get('wall_s',0.))
        within=int(h.attrs['within']) if implicit else 0
    if not implicit:
        path=folder/'steel-handoff.h5'
        wall=float(json.loads((folder/'explicit-original'/'progress.json').read_text(encoding='utf8'))['wall_s'])
    s=Steel(path)
    if t>s.time or not 0<=within<PER or not -1.e-11<=s.time-(s.frame/FPS+within*DT)<DT:
        raise ValueError('Steel checkpoint clocks do not match')
    return s,within,wall

def prepare(f,s,folder):
    tr=f['trajectory']
    frame=s.frame
    if int(f.attrs['frame'])<frame or min(len(d) for d in tr.values())<frame+1:
        raise ValueError('Incomplete trajectory prefix')
    cfg=s.config
    if int(f.attrs['frame'])>frame:
        if frame<cfg['switch_frame']:raise ValueError('Refusing to discard explicit data')
        # An interrupted implicit append may have flushed HDF5 before the
        # atomic checkpoint replacement. Only discard that uncommitted tail.
        if json.loads(f.attrs['config_json']).get('integrator')!=METHOD:
            raise ValueError('Unexpected explicit frames beyond handoff')
    if frame==cfg['switch_frame'] and s.steps==cfg['switch_steps']:
        for k,v in [('q',s.a['q'].get()),('p',s.a['p'].get()[:,:3]),('g',s.a['g'].get()),
                    ('fields',s.a['diag'].get().astype('f4'))]:
            np.testing.assert_array_equal(tr[k][frame],v)
    for d in tr.values():
        if len(d)!=frame+1:d.resize(frame+1,axis=0)
    f.attrs['frame']=frame
    f.attrs['config_json']=json.dumps(cfg,ensure_ascii=False)
    f.attrs['status']='running'
    f.attrs['integration']='Explicit through switch_frame inclusive. Generalized-alpha endpoint thereafter. g[6] is actual last step.'
    f.flush()
    write(folder/'config.json',cfg)

def append(f,s):
    tr=f['trajectory']
    a=s.a
    index=s.frame
    if abs(s.time-index/FPS)>1.e-12:raise ValueError('Non-aligned output clock')
    for k,v in [('g',a['g'].get()),('q',a['q'].get()),('p',a['p'].get()[:,:3]),
                ('fields',a['diag'].get().astype('f4')),('t',index/FPS)]:
        d=tr[k];d.resize(index+1,axis=0);d[index]=v
    f.attrs['frame']=index
    f.flush()

def resume(folder,event='',*,limit_frames=300):
    start=time.perf_counter()
    stream=cp.cuda.Stream(non_blocking=True)
    with stream:
        s,within,prior=restore(folder)
        def elapsed():return prior+time.perf_counter()-start
        def notify(phase,**kw):
            data=dict(pid=os.getpid(),name='steel',frame=s.frame,end_s=s.config['end_time'],
                      phase=phase,wall_s=elapsed(),last_update=time.time(),**s.status(),**kw)
            write(folder/'progress.json',data)
            print(json.dumps(data,ensure_ascii=False),flush=True)
            if phase in ('stopped','complete'):write(folder/'summary.json',data)
        sent=False
        with h5py.File(folder/'simulation.h5','r+') as f:
            prepare(f,s,folder)
            last_save=last_notice=time.perf_counter()
            while s.frame<limit_frames:
                target=(s.frame*PER+within+1)/(FPS*PER)
                try:s.interval(target)
                except ArithmeticError as exc:
                    checkpoint(folder,s,within,elapsed())
                    f.attrs['status']='stopped';f.attrs['reason']=str(exc);f.flush()
                    notify('stopped',reason=str(exc))
                    return
                within+=1
                if within==PER:
                    within=0;s.frame+=1
                    append(f,s)
                now=time.perf_counter()
                if not sent or within==0 or now-last_save>=30.:
                    checkpoint(folder,s,within,elapsed())
                    last_save=now
                if not sent or now-last_notice>=1. or within==0:
                    notify('running')
                    last_notice=now
                    if not sent:
                        ready(event)
                        sent=True
            f.attrs['status']='complete'
            f.flush()
        notify('complete')
