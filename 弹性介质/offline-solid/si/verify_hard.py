import json,pathlib
import numpy as np,h5py
from solid import Solid
from hard_rigid import field,solve
from hard_elastic import modes,modal_propagator,evolve,MU,MUV,RELAX,H
HERE=pathlib.Path(__file__).resolve().parent
result={}
with Solid(n=3,t=-6,params=dict(mu=0.,lam=0.,muv=0.,relax=.4),radius=3,speed=.4) as s:
 s.q[:]=s.reference;s.q[:,2]*=-.3;s.q[:,0]+=.4
 rng=np.random.default_rng(3);s.v[:]=rng.normal(0,.2,s.v.shape)
 rhs=s.derivative()[3*s.nv:6*s.nv].reshape(-1,3);expected=field(s.q[:,[0,2]],s.v[:,[0,2]])[0]
 err=float(abs(rhs[:,[0,2]]-expected).max());assert err<2e-13;assert abs(rhs[:,1]).max()<2e-14;result['field_vs_exact_SI_dust_rhs']=err
lam,U=modes(8);T,omega=modal_propagator(lam,1/120);F=np.sin(np.arange(len(lam)))*.03;a=F/(MU*lam)
X=np.column_stack([a,np.zeros_like(a),a,F/(omega*omega),np.zeros_like(a),np.zeros_like(a)]);end=np.einsum('ijk,ik->ij',T,X)
err=float(abs(end[:,:3]-X[:,:3]).max());assert err<1e-14;result['static_Maxwell_equilibrium_error']=err
for label,offset in [('near',-1),('center',0),('far',1)]:
 a=json.loads((HERE/'results'/f'hard_{label}_rigid_q10/summary.json').read_text());b=json.loads((HERE/'results'/f'hard_{label}_p16_dt240/summary.json').read_text())
 err=max(abs(a['omega_world']-b['omega_world']),np.max(abs(np.array(a['center_velocity_chart'])-b['center_velocity_chart'])));assert err<2e-9
 result[label]=dict(quadrature_10_14_difference=err)
 path=HERE/'results'/f'hard_{label}_p16_dt240/simulation.h5'
 with h5py.File(path) as f:
  lam=f['stiffness_eigenvalues'][:];F=f['modal_force'][1000:1201];old=f['elastic_state'][1000];heat0=f['modal_heat'][1000];target=f['elastic_state'][1200];targetheat=f['modal_heat'][1200]
 state,heat,_=evolve(F,lam,1/240,old,heat0);err=float(abs(state[-1]-target).max());he=float(abs(heat[-1]-targetheat).max());assert err<1e-18 and he<1e-20;result[label].update(restart_max_state_error=err,restart_heat_error=he)
(HERE/'verification_hard.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
