"""Restore the saved central sheet only; never expand to a volume."""
import json
import h5py,numpy as np
from dust import advance,coast,rhs,L

def restore(path,tau=None):
    """Return config, reference_xz, exact/reintegrated state at requested tau.

    Five columns are x,s,px/m,ps/m,elapsed particle proper time. y=py=0.
    Saved frames restore bit-for-bit. Between frames, replay the same ODE from
    the preceding frame. After the coast epoch, use exact inertial motion.
    No density or single-valued velocity-field assumption is imposed at folds.
    """
    with h5py.File(path,'r') as f:
        cfg=json.loads(f.attrs['config_json']);ref=f['reference_xz'][:]
        tau=float(f['final'].attrs['tau']) if tau is None else float(tau)
        ct=float(f['coast'].attrs['tau']);eps=1/cfg['c']**2
        if tau>=ct:return cfg,ref,coast(f['coast/state'][:],tau-ct,eps)
        ts=f['trajectory/tau'][:]
        if tau<ts[0]:raise ValueError('Requested time predates the initial saved sheet.')
        i=int(np.searchsorted(ts,tau,side='right')-1);state=f['trajectory/state'][i]
        if tau>ts[i]+1e-12:advance(state,tau-ts[i],cfg['dt_max'],eps)
        return cfg,ref,state

def exterior_events(cfg,tau,state):
    """Actual exterior [T,X,Y,Z] events; NaN inside the curved throat.

    Points at a common tau need not have a common entrance LAB T.
    This mapping is for physical trajectories, not retarded optical rendering.
    """
    q=state[:,:2];out=np.full((len(q),4),np.nan)
    left=q[:,1]<=-L;right=q[:,1]>=L
    out[left]=np.column_stack([np.full(left.sum(),tau),-10+q[left,0],np.zeros(left.sum()),.3-L-q[left,1]])
    gamma=1/np.sqrt(1-(.4/cfg['c'])**2);angle=gamma*tau*.4/3;z=.3+q[right,1]-L
    out[right,0]=gamma*(tau+.4*z/cfg['c']**2)
    out[right,1]=np.cos(angle)*(3+q[right,0])-np.sin(angle)*gamma*z
    out[right,2]=0
    out[right,3]=-np.sin(angle)*(3+q[right,0])-np.cos(angle)*gamma*z
    return out
