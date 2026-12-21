"""Recover complete FEM states, interpolate the trajectory, map chart events.
No renderer / browser is required. The entry's laboratory time is generally
different from the shared throat coordinate tau. Never ignore that difference.
"""
import pathlib,json
import h5py,numpy as np
ELL=np.pi*.12/2

def restore(path,checkpoint='final',threads=8,gpu=False):
    from solid import Solid,settime
    with h5py.File(path) as f:
        factory=Solid
        if gpu:
            from gpu import GPUSolid
            factory=GPUSolid
        cfg=json.loads(f.attrs['config_json']);geom=cfg['geometry'];s=factory(cfg['n'],threads,cfg['material'],speed=geom['center_speed'],offset=geom.get('cube_radial_offset',0),radius=-1,spin=geom['lab_omega'],body_speed=geom.get('body_speed',0),law=cfg.get('law','causal'),c=cfg.get('solver_c',cfg['c_m_s']))
        group=f[checkpoint];s.y[:]=group['state'][:];settime(s.h,float(group.attrs['tau']))
        if gpu:s.upload()
    return s

def restore_at(path,tau,threads=8,gpu=True):
    """Recover q, v, internal strain Z and heat at any saved-range time.
    Replay the original integration schedule from the preceding checkpoint;
    internal state variables are not interpolated or reconstructed from shape.
    """
    with h5py.File(path) as f:
        cfg=json.loads(f.attrs['config_json']);times=f['trajectory/tau'][:]
        if tau<times[0]-1e-9 or tau>times[-1]+1e-9:raise ValueError('time outside numerical trajectory')
        tau=float(np.clip(tau,times[0],times[-1]))
        choices=[(float(g.attrs['tau']),'checkpoints/'+name) for name,g in f['checkpoints'].items() if float(g.attrs['tau'])<=tau+1e-12]
        if float(f['final'].attrs['tau'])<=tau+1e-12:choices.append((float(f['final'].attrs['tau']),'final'))
        start,key=max(choices);targets=times[(times>start+1e-12)&(times<=tau+1e-12)]
    s=restore(path,key,threads,gpu)
    for target in targets:s.advance(float(target),cfg['dt_max'])
    if tau>s.t+1e-12:s.advance(tau,cfg['dt_max'])
    if gpu:s.sync()
    return s

def sample(path,tau,indices=None):
    """Cubic Hermite interpolation: output q,dq/dtau at a common chart time."""
    with h5py.File(path) as f:
        ts=f['trajectory/tau'][:]
        if tau<ts[0]-1e-9 or tau>ts[-1]+1e-9:raise ValueError('time outside saved trajectory')
        tau=float(np.clip(tau,ts[0],ts[-1]));i=int(np.clip(np.searchsorted(ts,tau)-1,0,len(ts)-2))
        h=ts[i+1]-ts[i];u=(tau-ts[i])/h
        q0,q1=f['trajectory/q'][i:i+2];v0,v1=f['trajectory/v'][i:i+2]
        if indices is not None:q0,q1,v0,v1=[x[indices] for x in (q0,q1,v0,v1)]
        q=(2*u**3-3*u*u+1)*q0+(u**3-2*u*u+u)*h*v0+(-2*u**3+3*u*u)*q1+(u**3-u*u)*h*v1
        v=((6*u*u-6*u)/h)*(q0-q1)+(3*u*u-4*u+1)*v0+(3*u*u-2*u)*v1
        return q,v

def world_events(tau,q,exit_center=(-3,0,0),entry_center=(3,0,0),spin=.25):
    """Exterior events; throat points have no external 3-D position.

    Equal chart times ARE equal exterior lab times for this axial roll.
    Preserved gluing reflects x at the entry and z at the exit.
    """
    q=np.asarray(q);out=np.full((*q.shape[:-1],4),np.nan)
    left=q[...,2]<=-ELL;right=q[...,2]>=ELL
    out[left,0]=tau;out[left,1:]=np.array(exit_center)+np.stack([q[left,0],q[left,1],.3-ELL-q[left,2]],-1)
    cc=np.cos(spin*tau);ss=np.sin(spin*tau);x,y,s=q[right].T
    out[right,0]=tau;out[right,1:]=np.array(entry_center)+np.stack([-cc*x-ss*y,-ss*x+cc*y,.3+s-ELL],-1)
    return out


def surface_faces(n):
    """Outward quad faces in material reference orientation; node IDs full mesh."""
    faces=[];idx=lambda a,b,c:a+(n+1)*(b+(n+1)*c)
    for axis in range(3):
        axes=[(axis+1)%3,(axis+2)%3]
        for side in [0,n]:
            for a in range(n):
                for b in range(n):
                    row=[]
                    for da,db in [(0,0),(1,0),(1,1),(0,1)]:
                        q=[0,0,0];q[axis]=side;q[axes[0]]=a+da;q[axes[1]]=b+db;row.append(idx(*q))
                    faces.append(row if side==n else row[::-1])
    return np.array(faces,dtype='i4')
