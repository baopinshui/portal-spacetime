from pathlib import Path
import sys,json,time
import numpy as np,h5py,mpmath as mp
O=Path(__file__).resolve().parent;H=O/'highres';sys.path.insert(0,str(H/'dust-precision'))
from compute import constants,entry,evaluate
from transfer import solve_mp,solve_double,flow
def reference(sol,te,x0,tau,eps,v,g,L,X,Z):
 end=sol(mp.mpf(1));tx=te+end[3]
 if tau<=te:
  th=g*tau*v/3;return [mp.cos(th)*(3+X)-mp.sin(th)*Z-3,(-mp.sin(th)*(3+X)-mp.cos(th)*Z)/g,mp.mpf(0),-g*v]
 if tau>=tx:return [end[0]+end[1]/g*(tau-tx),-L+end[2]/g*(tau-tx),end[1],end[2]]
 z=(tau-te)/end[3]
 for _ in range(12):
  yy=sol(z);dz=(yy[3]+te-tau)/flow(z,yy,eps,mp)[3];z=min(mp.mpf(1),max(mp.mpf(0),z-dz))
  if abs(dz)<mp.mpf('1e-42'):break
 yy=sol(z);return [yy[0],L*(1-2*z),yy[1],yy[2]]
results={};wall=time.perf_counter()
for case,name in [('relativistic_center','dust_rel_flip'),('si_center','dust_si_flip')]:
 mp.mp.dps=50;eps,v,g,L=constants(case);dest=H/'dust-precision'/case
 coeff=[[mp.mpf(x) for x in row] for row in json.loads((dest/'transfer_coefficients.json').read_text())['coefficients']]
 profiles=[];worst_template=mp.mpf(0);worst_saved=0;worst_p=mp.mpf(0);refs={}
 with h5py.File(H/'production'/name/'simulation.h5') as f:
  ts=f['trajectory/tau'][:];idx=np.arange(0,len(ts),6)
  for iz in [0,64,128]:
   for ix in [0,64,128]:
    X=mp.mpf('.44')*(mp.mpf(ix)/64-1);Z=mp.mpf('.44')*(mp.mpf(iz)/64-1);x0,te=entry(X,Z,g);key=str(x0)
    if key not in refs:refs[key]=solve_mp(x0,eps,'1e-34',26)
    sol=refs[key];end=sol(mp.mpf(1));e=max(abs(a-b) for a,b in zip(end,evaluate(coeff,x0)));worst_template=max(worst_template,e)
    state=f['trajectory/state'][:,iz*129+ix,:];diff=[]
    for k in idx:
     ref=reference(sol,te,x0,mp.mpf(float(ts[k])),eps,v,g,L,X,Z);diff.append(max(float(abs(mp.mpf(float(state[k,j]))-ref[j])) for j in range(4)))
    worst_saved=max(worst_saved,max(diff));worst_p=max(worst_p,max(abs(sol(mp.mpf(j)/20)[1])+abs(sol(mp.mpf(j)/20)[2]+g*v) for j in range(21)))
    profiles.append(dict(ix=ix,iz=iz,entry_x=str(x0),max_saved_state_difference=max(diff),template_difference=mp.nstr(e,20)))
    print(name,'ray',ix,iz,'difference',max(diff),flush=True)
 refinement=[]
 for xs in ['-.371','.073','.389']:
  mp.mp.dps=40;e0,_,_,_=constants(case);low=solve_mp(mp.mpf(xs),e0,'1e-25',20);ys=[[mp.nstr(a,40) for a in low(mp.mpf(j)/20)] for j in range(21)]
  mp.mp.dps=50;eps,v,g,L=constants(case);high=solve_mp(mp.mpf(xs),eps,'1e-34',26);err=max(abs(a-mp.mpf(b)) for j in range(21) for a,b in zip(high(mp.mpf(j)/20),ys[j]))
  double=solve_double(float(xs),float(eps),3e-14,True);de=max(abs(float(a)-b) for j in range(21) for a,b in zip(high(mp.mpf(j)/20),double.sol(j/20)))
  refinement.append(dict(entry_x=xs,precision_40_vs50_max_state=mp.nstr(err,20),independent_double_full_Hamilton_max_state=float(de)))
 with h5py.File(H/'production'/name/'simulation.h5') as p,h5py.File(H/'dust-check'/name/'simulation.h5') as c:
  err=0.
  for k in range(len(c['trajectory/tau'])):
   fine=p['trajectory/state'][k].reshape(129,129,5)[::8,::8].reshape(-1,5);err=max(err,float(abs(fine-c['trajectory/state'][k]).max()))
 report=dict(case=name,reference_dps=50,max_saved_state_difference=worst_saved,max_template_vs50=mp.nstr(worst_template,20),momentum_invariant_drift_in_unconstrained_50digit_solve=mp.nstr(worst_p,20),tolerance_and_maxstep_refinement=err,profiles=profiles,independent_precision_checks=refinement)
 assert worst_saved<1e-9 and err<1e-9
 (dest/'quality.json').write_text(json.dumps(report,indent=2));results[name]=report
(H/'dust-quality.json').write_text(json.dumps(dict(cases=results,wall_seconds=time.perf_counter()-wall),indent=2));print('COMPLETE dust precision validation',flush=True)
