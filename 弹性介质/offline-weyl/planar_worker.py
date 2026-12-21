"""Recoverable high-resolution steel plane job. Only this folder is writable."""
import json,os,sys,time,traceback,msvcrt
from pathlib import Path
from worker import ready,write
import h5py,numpy as np
from planar_steel import Plane,FPS,FRONT,SIDE,A,TARGET,FRAME,END,RESOLUTION

def replace(tmp,path):
    for i in range(10):
        try:os.replace(tmp,path);return
        except PermissionError:
            if i==9:raise
            time.sleep(.03)

def frame_data(s):
    a=s.a
    return dict(g=a['g'].get(),q=a['q'].get()[:,[0,2,3]],p=a['p'].get()[:,[0,2]],
                fields=a['diag'].get().astype('f4'))

def create(folder,s):
    path=folder/'simulation.h5'
    with h5py.File(path,'x') as f:
        f.attrs.update(config_json=json.dumps(s.config),frame=-1,status='initializing',
            columns='q=x,s,b; p=p_x,p_s; fields=J,von_Mises_Pa,damage,stored_J_m3,plastic_strain',
            clock='g=lambda_A,t_A,dlog_lambda,tail_A,step,t_B,dt,front_A,rear_min_s,near_rate2,max_contact_phase,tail_B')
        f.create_dataset('reference',data=s.ref)
        f.create_dataset('triangles',data=s.tri[:,:3])
        f.create_dataset('mass',data=s.mass)
        f.create_dataset('original_rear',data=np.arange(0,s.nn,s.n+1,dtype='i4'))
        tr=f.create_group('trajectory')
        for key,a in {'t':np.array(0.,'d'),**frame_data(s)}.items():
            tr.create_dataset(key,(0,)+a.shape,maxshape=(None,)+a.shape,chunks=(1,)+a.shape,dtype=a.dtype)

def append(folder,s,frame,phase):
    data=frame_data(s)
    with h5py.File(folder/'simulation.h5','r+') as f:
        tr=f['trajectory']
        if int(f.attrs['frame'])+1!=frame:raise ValueError('Trajectory index mismatch')
        if frame and tr['t'][frame-1]>=data['g'][5]:raise ValueError('Nonmonotone output clock')
        for k,v in {**data,'t':data['g'][5]}.items():
            tr[k].resize(frame+1,axis=0);tr[k][frame]=v
        f.attrs['frame']=frame;f.attrs['status']=phase

def commit(folder,s,frame,wall):
    tmp=folder/'checkpoint.new.h5'
    with h5py.File(tmp,'w') as f:
        f.attrs.update(frame=frame,wall_s=wall,config=json.dumps(s.config))
        for k,v in s.a.items():f[k]=v.get()
    replace(tmp,folder/'checkpoint.h5')

def restore(folder,s):
    with h5py.File(folder/'checkpoint.h5','r') as f:
        if json.loads(f.attrs['config'])!=s.config:raise ValueError('Checkpoint parameters differ')
        frame=int(f.attrs['frame']);prior=float(f.attrs['wall_s'])
        s.restore(f,frame)
    g=s.a['g'].get()
    if g[8]>=TARGET:raise ValueError('Already reached target')
    if not frame/FPS-1.e-10<=g[5]<(frame+1)/FPS:raise ValueError('Checkpoint clock mismatch')
    with h5py.File(folder/'simulation.h5','r+') as f:
        if min(len(v) for v in f['trajectory'].values())<frame+1:raise ValueError('Incomplete frame prefix')
        for d in f['trajectory'].values():d.resize(frame+1,axis=0)
        f.attrs['frame']=frame;f.attrs['status']='running'
    return frame,prior

def preview(folder,s):
    # Nodal view on the unfolded chart. Show detached particles as well.
    q=s.a['q'].get();w,h=600,340;scale=173
    img=np.empty((h,w,3),'u1');img[:]=(12,22,32)
    img[:,::43]=(22,37,52);img[::43,:]=(22,37,52)
    for z,col in [(-A,(81,205,197)),(A,(255,193,123)),(TARGET,(152,174,204))]:
        j=round(w/2+scale*z)
        img[::3 if z==TARGET else 1,j:j+2]=col
    X=np.rint(w/2+q[:,2]*scale).astype('i4')
    Y=np.rint(h/2-q[:,0]*scale).astype('i4')
    shade=np.floor((s.ref/SIDE+.5)*12).sum(axis=1).astype('i4')&1
    colors=np.array([[218,161,99],[255,220,161]],'u1')[shade]
    ok=(X>=0)&(X<w)&(Y>=0)&(Y<h)
    img[Y[ok],X[ok]]=colors[ok]
    path=folder/'nodes.ppm';tmp=folder/'nodes.new.ppm'
    tmp.write_bytes(f'P6\n{w} {h}\n255\n'.encode()+img.tobytes())
    replace(tmp,path)

def run(folder,event='',n=RESOLUTION):
    start=time.perf_counter();prior=0.;s=Plane(n)
    def wall():return prior+time.perf_counter()-start
    path=folder/'progress.json'
    if (folder/'checkpoint.h5').exists():
        frame,prior=restore(folder,s)
    else:
        write(folder/'config.json',s.config)
        create(folder,s)
        for frame in range(round(FRONT*FPS)+1):
            s.ballistic(frame/FPS)
            append(folder,s,frame,'running')
        commit(folder,s,frame,wall())
    tick=t0=time.perf_counter();base=s.steps
    def notify(phase,reason=''):
        nonlocal tick
        s0=s.summary()
        info=dict(phase=phase,reason=reason,pid=os.getpid(),n=n,frame=frame,
                  last_update=time.time(),wall_s=wall(),step_rate=(s.steps-base)/max(1.e-6,time.perf_counter()-t0),
                  target_s=TARGET,**s0)
        write(path,info)
        try:preview(folder,s)
        except OSError:pass
        if phase!='running':write(folder/'summary.json',info)
        if phase!='running' or not sent or time.perf_counter()-tick>=30:
            print(json.dumps(info,ensure_ascii=False),flush=True);tick=time.perf_counter()
    sent=False;last=last_save=time.perf_counter()
    while True:
        try:flag=s.advance(4 if sent else 2)
        except ArithmeticError as exc:
            commit(folder,s,frame,wall())
            with h5py.File(folder/'simulation.h5','r+') as f:
                f.attrs['status']='stopped';f.attrs['reason']=str(exc)
            notify('stopped',str(exc));return
        if flag==END:
            g=s.a['g'].get()
            rear=s.a['q'][::n+1,2].get()
            if g[11]<0 or rear.min()<TARGET or abs(g[8]-rear.min())>1.e-12:
                raise ArithmeticError('Rear event mismatch')
            frame+=1
            append(folder,s,frame,'complete')
            commit(folder,s,frame,wall())
            notify('complete','原后缘全部越过 B 出口 0.88 m，已停止。')
            return
        if flag==FRAME:
            frame+=1
            append(folder,s,frame,'running')
            s.set_frame(frame+1)
        now=time.perf_counter()
        if flag==FRAME or now-last_save>=45.:
            commit(folder,s,frame,wall());last_save=now
        if not sent or flag==FRAME or now-last>=1.5:
            notify('running');last=now
            if not sent:
                ready(event);sent=True

def main():
    folder=Path(sys.argv[1]).resolve();folder.mkdir(exist_ok=True,parents=True)
    event=sys.argv[2] if len(sys.argv)>2 else ''
    with (folder/'job.lock').open('a+b') as lock:
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:ready(event);return
        try:
            if not (folder/'summary.json').exists():run(folder,event)
        except BaseException as exc:
            traceback.print_exc()
            path=folder/'progress.json'
            info=json.loads(path.read_text(encoding='utf8')) if path.exists() else {}
            write(path,dict(info,phase='error',reason=str(exc),last_update=time.time()))
            raise
        finally:ready(event)

if __name__=='__main__':main()
