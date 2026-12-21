import json,time,sys
import numpy as np
from solid import *
law=sys.argv[1] if len(sys.argv)>1 else 'lognh'
base_eval=native_eval
native_eval=lambda x:base_eval(x,law)
BaseSolid=Solid
params=dict(mu=.18,lam=0,muv=.1,relax=.4) if law=='causal' else DEFAULT
Solid=lambda **kw:BaseSolid(**kw,params=params,law=law)
rng=np.random.default_rng(20261114);errors={k:0. for k in ['p','mass','P','metric_force','drift']}
for trial in range(30):
    x=np.zeros(34);x[:9]=(np.eye(3)+rng.normal(0,.035,(3,3))).ravel();x[9:18]=rng.normal(0,.03,9);x[18:21]=[.2,.1,rng.uniform(-.18,.18)];x[21:24]=rng.normal(0,.07,3);x[24:33]=(np.eye(3)+.01*np.ones((3,3))).ravel();x[33]=.005
    out=native_eval(x);eps=1e-6
    for j in range(3):
        xp=x.copy();xm=x.copy();xp[21+j]+=eps;xm[21+j]-=eps;ep,em=native_eval(xp),native_eval(xm)
        errors['p']=max(errors['p'],abs((ep[37]-em[37])/(2*eps)-out[j]))
        errors['mass']=max(errors['mass'],np.max(np.abs((ep[:3]-em[:3])/(2*eps)-out[3:12].reshape(3,3)[:,j])))
        xp=x.copy();xm=x.copy();xp[18+j]+=eps;xm[18+j]-=eps
        errors['metric_force']=max(errors['metric_force'],abs((native_eval(xp)[37]-native_eval(xm)[37])/(2*eps)-out[21+j]))
    for j in range(9):
        xp=x.copy();xm=x.copy();xp[j]+=eps;xm[j]-=eps
        errors['P']=max(errors['P'],abs((native_eval(xp)[37]-native_eval(xm)[37])/(2*eps)-out[12+j]))
    direction=np.zeros(34);direction[:9]=x[9:18];direction[18:21]=x[21:24];direction[24:33]=out[27:36];direction[33]=out[36]
    errors['drift']=max(errors['drift'],np.max(np.abs((native_eval(x+eps*direction)[:3]-native_eval(x-eps*direction)[:3])/(2*eps)-out[24:27])))
assert max(errors.values())<2e-8,errors
print('PASS analytic action derivatives',errors,flush=True)
records={}
for mode in [1,3,0]:
    with Solid(n=5,mode=mode) as s:
        dy=s.derivative();acc=dy[3*s.nv:6*s.nv].reshape(-1,3)
        if mode:assert abs(acc).max()<1e-10
        else:
            expected=np.zeros_like(acc);z=s.q[:,2]-.0+ .3-ELL
            expected[:,0]=-(4/3)*(6+s.q[:,0])/144
            expected[:,2]=-(4/3)*z/144
            assert abs(acc-expected).max()<2e-10,(acc,expected)
        start=s.q.copy();s.advance(-2.7,.001)
        if mode:assert abs(s.q-start-s.v*.3).max()<1e-10
        records[str(mode)]=float(np.abs(acc).max())
print('PASS inertial/boosted stress-free body and accelerated-coordinate free body',records,flush=True)
with Solid(n=6,mode=2) as s:
    start=time.perf_counter();d,p,e=s.diag();E0=e.sum();s.advance(0,.003);d,p,e=s.diag()
    drift=abs(e.sum()/E0-1);assert drift<1e-5,drift
    print('PASS damped solid total energy',{'relative_drift':drift,'heat':s.heat.mean(),'P':p.sum(0).tolist(),'seconds':time.perf_counter()-start},flush=True)
(HERE/('verification_'+law+'.json')).write_text(json.dumps(dict(action_derivatives=errors,free_body_acceleration=records),indent=2))
