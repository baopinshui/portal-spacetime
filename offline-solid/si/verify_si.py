import json,time,ctypes as C
import numpy as np
from solid import *

def checks():
 rng=np.random.default_rng(20261114);records={}
 for c in [1.,10.,C_SI,0.]:
  err={k:0. for k in ['p','mass','P','metric_force','drift']}
  for trial in range(12):
   x=np.zeros(34);x[:9]=(np.eye(3)+rng.normal(0,.035,(3,3))).ravel();x[9:18]=rng.normal(0,.03,9);x[18:21]=[.2,.1,rng.uniform(-.18,.18)];x[21:24]=rng.normal(0,.07,3);x[24:33]=(np.eye(3)+.01*np.ones((3,3))).ravel();x[33]=.005
   f=lambda x:native_eval(x,c);out=f(x);h=1e-6
   for j in range(3):
    xp=x.copy();xm=x.copy();xp[21+j]+=h;xm[21+j]-=h;ep,em=f(xp),f(xm)
    err['p']=max(err['p'],abs((ep[37]-em[37])/(2*h)-out[j]));err['mass']=max(err['mass'],float(abs((ep[:3]-em[:3])/(2*h)-out[3:12].reshape(3,3)[:,j]).max()))
    xp=x.copy();xm=x.copy();xp[18+j]+=h;xm[18+j]-=h;err['metric_force']=max(err['metric_force'],abs((f(xp)[37]-f(xm)[37])/(2*h)-out[21+j]))
   for j in range(9):
    xp=x.copy();xm=x.copy();xp[j]+=h;xm[j]-=h;err['P']=max(err['P'],abs((f(xp)[37]-f(xm)[37])/(2*h)-out[12+j]))
   d=np.zeros(34);d[:9]=x[9:18];d[18:21]=x[21:24];d[24:33]=out[27:36];d[33]=out[36]
   err['drift']=max(err['drift'],float(abs((f(x+h*d)[:3]-f(x-h*d)[:3])/(2*h)-out[24:27]).max()))
  assert max(err.values())<2e-8,(c,err);records[str(c)]=err;print('ACTION',c,err,flush=True)
 # Compare the independent old c=1 implementation, including every state RHS.
 old=C.CDLL(str(HERE.parent/'solid.dll'))
 def fun(name,args,restype):
  f=getattr(old,name);f.argtypes=args;f.restype=restype;return f
 create0=fun('solid_create',[C.c_int,C.c_int],V);h=create0(5,4)
 fun('solid_material',[V]+[C.c_double]*4,None)(h,.18,0,.1,.4)
 fun('solid_law',[V,C.c_int],None)(h,1)
 fun('solid_orbit',[V,C.c_double,C.c_double],None)(h,.4,1)
 fun('solid_geometry',[V]+[C.c_double]*3,None)(h,3,.2,.5)
 fun('solid_init',[V,C.c_double,C.c_int],None)(h,-6,0)
 with Solid(n=5,threads=4,t=-6,speed=.4,radius=3,offset=1,c=1) as s:
  rhs0=np.ctypeslib.as_array(fun('solid_rhs',[V],P)(h),shape=s.y.shape).copy()
  error=float(abs(rhs0-s.derivative()).max());assert error<2e-12;records['c1_old_rhs_error']=error
 fun('solid_destroy',[V],None)(h)
 with Solid(n=5,threads=4,t=-6,speed=.4,radius=3,offset=1) as a,Solid(n=5,threads=4,t=-6,speed=.4,radius=3,offset=1,c=0) as b:
  error=float(abs(a.derivative()-b.derivative()).max());assert error<1e-12;records['SI_vs_infinite_c_rhs_error']=error
 with Solid(n=6,mode=2,t=0,threads=4) as s:
  d,p,e=s.diag();E0=e.sum();s.advance(2,.003);d,p,e=s.diag();drift=float(abs(e.sum()/E0-1));assert drift<5e-5;records['reduced_energy_flat_strained_drift']=drift
 from gpu import GPUSolid
 for c in [10.,C_SI,0.]:
  with Solid(n=6,t=-6,speed=.4,radius=3,offset=1,c=c,threads=4) as cpu,GPUSolid(n=6,t=-6,speed=.4,radius=3,offset=1,c=c,threads=4) as gpu:
   gpu.grhs(gpu.gy);error=float(abs(cpu.derivative()-gpu.gk.get()).max());assert error<2e-11
   cpu.advance(-5.8,.003);gpu.advance(-5.8,.003);gpu.sync();e2=float(abs(cpu.y-gpu.y).max());assert e2<2e-11
   a=gpu.fast_stats();d,p,e=cpu.diag();b=motion_stats(cpu,d,p,e)|sound_bound(cpu,d)
   fields=['energy','min_stretch','max_stretch','sound_speed_upper_bound'];e3=max(abs(a[k]-b[k]) for k in fields);assert e3<1e-10,(a,b)
   records['gpu_'+str(c)]=dict(rhs=error,trajectory=e2,diagnostic=e3);print('GPU',c,records['gpu_'+str(c)],flush=True)
 (HERE/'verification.json').write_text(json.dumps(records,indent=2));print('ALL SI CHECKS PASSED',flush=True)
if __name__=='__main__':checks()
