"""Full state restoration and saved-trajectory sampling for the five new FEM runs."""
from pathlib import Path
import importlib.util,json
import numpy as np,h5py
O=Path(__file__).resolve().parent
def module(kind):
 spec=importlib.util.spec_from_file_location('highres_'+kind+'_solid',O/kind/'solid.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def restore(path,tau=None):
 with h5py.File(path) as f:
  cfg=json.loads(f.attrs['config_json']);kind='soft' if cfg['SI_limit'] else 'rel';m=module(kind);kw=cfg['parameters'].copy();s=m.Solid(**kw)
  if tau is None:
   s.y[:]=f['final/state'][:];m.settime(s.h,float(f['final'].attrs['tau']));return s,cfg
  ts=f['trajectory/tau'][:]
  if tau<ts[0] or tau>ts[-1]+1e-10:raise ValueError('Outside saved evolution')
  cp=max((g for g in f['checkpoints'].values() if g.attrs['tau']<=tau+1e-10),key=lambda g:g.attrs['tau'])
  s.y[:]=cp['state'][:];m.settime(s.h,float(cp.attrs['tau']));s.advance(tau,cfg['dt_max']);return s,cfg
def sample(path,tau,indices=None):
 with h5py.File(path) as f:
  ts=f['trajectory/tau'][:]
  if tau<ts[0]-1e-10 or tau>ts[-1]+1e-10:raise ValueError('Outside saved evolution')
  k=max(0,min(len(ts)-2,int(np.searchsorted(ts,tau)-1)));dt=ts[k+1]-ts[k];u=np.clip((tau-ts[k])/dt,0,1)
  ix=slice(None) if indices is None else indices
  q0=f['trajectory/q'][k][ix];q1=f['trajectory/q'][k+1][ix];v0=f['trajectory/v'][k][ix];v1=f['trajectory/v'][k+1][ix]
  q=(2*u**3-3*u*u+1)*q0+(u**3-2*u*u+u)*dt*v0+(-2*u**3+3*u*u)*q1+(u**3-u*u)*dt*v1
  v=(6*u*u-6*u)*(q0-q1)/dt+(3*u*u-4*u+1)*v0+(3*u*u-2*u)*v1
  return q,v
