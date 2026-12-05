"""Small-strain, finite-frequency viscoelasticity around the computed rigid motion.
lambda=0 makes the symmetric x-z, y-independent linear problem an exact plane
strain reduction. Tensor Legendre Ritz functions satisfy free traction naturally.
The Maxwell modes advance by an exact matrix exponential for piecewise-linear
forcing, including their unresolved-in-the-render acoustic oscillations.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import pathlib,json,time,argparse
import numpy as np,h5py
from numpy.polynomial.legendre import legvander,leggauss,legder,legval
from scipy.linalg import eigh,expm
from hard_rigid import H,L,I,basis,evaluate,solve,field
HERE=pathlib.Path(__file__).resolve().parent
MU=4.5e6;MUV=2.5e6;RELAX=.4;RHO=1000.;PMAX=4;FINE_DT=1/120
def shapes(A,p,derivatives=False):
 vx=legvander(A[:,0]/H,p)*np.sqrt(2*np.arange(p+1)+1);vz=legvander(A[:,1]/H,p)*np.sqrt(2*np.arange(p+1)+1)
 B=(vz[:,:,None]*vx[:,None,:]).reshape(len(A),-1)
 if not derivatives:return B
 dx=np.column_stack([legval(A[:,0]/H,legder(np.eye(p+1)[i]))*np.sqrt(2*i+1)/H for i in range(p+1)])
 dz=np.column_stack([legval(A[:,1]/H,legder(np.eye(p+1)[i]))*np.sqrt(2*i+1)/H for i in range(p+1)])
 return B,(vz[:,:,None]*dx[:,None,:]).reshape(len(A),-1),(dz[:,:,None]*vx[:,None,:]).reshape(len(A),-1)
def modes(p):
 cache=HERE/f'hard_modes_p{p}.npz'
 if cache.exists():
  f=np.load(cache);return f['lam'],f['U']
 g,w=leggauss(p+2);z,x=np.meshgrid(g,g,indexing='ij');A=np.column_stack([x.ravel(),z.ravel()])*H;W=np.outer(w,w).ravel()/4
 B,Gx,Gz=shapes(A,p,True);Kxx=Gx.T@(W[:,None]*Gx);Kzz=Gz.T@(W[:,None]*Gz);Kxz=Gz.T@(W[:,None]*Gx)
 K=np.block([[2*Kxx+Kzz,Kxz],[Kxz.T,Kxx+2*Kzz]])
 lam,U=eigh(K,check_finite=False,driver='evd');assert np.sum(lam<1e-7)==3,lam[:8];lam=lam[3:];U=U[:,3:]
 assert np.linalg.norm(U.T@U-np.eye(len(lam)),ord=np.inf)<2e-10
 np.savez_compressed(cache,lam=lam,U=U);return lam,U
def forcing(label,offset):
 dest=HERE/'results'/f'hard_{label}';dest.mkdir(parents=True,exist_ok=True);path=dest/'forcing.npz'
 if path.exists():return path
 wall=time.perf_counter();ts,Y,s=solve(offset,n=14,dt=FINE_DT);idx=np.flatnonzero(ts<=8+1e-10);loads=[]
 for k in idx:
  _,A,W,f,energy=evaluate(Y[k],18,True);B=shapes(A,PMAX);loads.append(np.r_[B.T@(W*f[:,0]),B.T@(W*f[:,1])])
  if k%480==0:print('FORCING',label,float(ts[k]),flush=True)
 np.savez_compressed(path,t=ts,y=Y,force=np.array(loads),force_indices=idx,p=PMAX,summary=json.dumps(s))
 (dest/'forcing_timing.json').write_text(json.dumps(dict(wall_seconds=time.perf_counter()-wall,rigid=s),indent=2));return path
def modal_propagator(lam,dt):
 omega=np.sqrt((MU+MUV)*lam);A=np.zeros((len(lam),6,6))
 A[:,0,1]=omega;A[:,1,0]=-omega;A[:,1,2]=MUV/(MU+MUV)*omega;A[:,1,3]=omega
 A[:,2,0]=1/RELAX;A[:,2,2]=-1/RELAX;A[:,3,4]=1;A[:,5,0]=1
 return expm(A*dt),omega
def evolve(F,lam,dt,initial=None,initial_heat=None):
 T,omega=modal_propagator(lam,dt);nf,nm=F.shape;state=np.zeros((nf,nm,3));heat=np.zeros((nf,nm));clipped=0.
 if initial is not None:state[0]=initial
 if initial_heat is not None:heat[0]=initial_heat
 scale=omega*omega
 for i in range(nf-1):
  old=state[i];a,b,z=old.T;slope=(F[i+1]-F[i])/dt
  X=np.column_stack([a,b/omega,z,F[i]/scale,slope/scale,np.zeros(nm)])
  end=np.einsum('ijk,ik->ij',T,X);a1=end[:,0];b1=omega*end[:,1];z1=end[:,2]
  state[i+1]=np.column_stack([a1,b1,z1])
  E0=.5*b*b+.5*MU*lam*a*a+.5*MUV*lam*(a-z)**2;E1=.5*b1*b1+.5*MU*lam*a1*a1+.5*MUV*lam*(a1-z1)**2
  work=F[i+1]*a1-F[i]*a-slope*end[:,5];dh=work-E1+E0
  clipped+=float(-np.minimum(dh,0).sum());heat[i+1]=heat[i]+np.maximum(dh,0)
 return state,heat,clipped
def reconstruct(A,coef,p):
 B=shapes(A,p);nb=B.shape[1];return np.column_stack([B@coef[:nb],B@coef[nb:]])
def run(label,offset,p=16,dt=1/120):
 started=time.perf_counter();fp=forcing(label,offset);f=np.load(fp);stride=round(dt/FINE_DT);assert abs(stride*FINE_DT-dt)<1e-12
 ts=f['t'][::stride];Y=f['y'][::stride];force0=f['force'];nb0=(PMAX+1)**2
 ids=np.array([j*(PMAX+1)+i for j in range(p+1) for i in range(p+1)]);ids=np.r_[ids,nb0+ids]
 sampled=force0[np.minimum(np.arange(len(ts))*stride,len(force0)-1)][:,ids]
 lam,U=modes(p);F=sampled@U;state,heat,clip=evolve(F,lam,dt)
 # Grid resolution is for measuring the converged polynomial field, not eight
 # masses or a forced undeformable cube. The complete modal state is retained.
 g=np.linspace(-H,H,49);z,x=np.meshgrid(g,g,indexing='ij');A=np.column_stack([x.ravel(),z.ravel()]);B,Gx,Gz=shapes(A,p,True);nb=(p+1)**2
 coef=state[:,:,0]@U.T;velcoef=state[:,:,1]@U.T;zcoef=state[:,:,2]@U.T
 mxdisp=mxstrain=mxv=0.;rows=[];nonlinear_bound=0.;minrim=np.inf
 for k in range(0,len(ts),max(1,round(.1/dt))):
  u=reconstruct(A,coef[k],p);v=reconstruct(A,velcoef[k],p);exx=Gx@coef[k,:nb];ezz=Gz@coef[k,nb:];exz=.5*(Gz@coef[k,:nb]+Gx@coef[k,nb:]);ev=np.linalg.eigvalsh(np.stack([exx,exz,exz,ezz],-1).reshape(-1,2,2));de=float(np.linalg.norm(u,axis=1).max());dv=float(np.linalg.norm(v,axis=1).max());strain=float(abs(ev).max())
  mxdisp=max(mxdisp,de);mxstrain=max(mxstrain,strain);mxv=max(mxv,dv)
  q=Y[k,:2]+(A+u)@basis(Y[k,4]).T;mask=np.abs(q[:,1])<=L
  if mask.any():minrim=min(minrim,float(2-np.sqrt(q[mask,0]**2+H*H).max()))
  rows.append(dict(t=float(ts[k]),max_displacement_m=de,max_strain=strain,nonrigid_v_rms=float(np.linalg.norm(state[k,:,1])),nonrigid_v_max=dv,heat_specific=float(heat[k].sum())))
  # Residual neglected by a leading small-strain split: the exact external
  # field evaluated on the deformed body plus rotating-frame correction.
  if k%max(1,round(.2/dt))==0 and ts[k]<=8:
   rhs,Aq,W,load,_=evaluate(Y[k],14,True);uq=reconstruct(Aq,coef[k],p);vq=reconstruct(Aq,velcoef[k],p);R=basis(Y[k,4]);r=Aq@R.T;q0=Y[k,:2]+r;v0=Y[k,2:4]+Y[k,5]*np.column_stack([r[:,1],-r[:,0]])
   ur=uq@R.T;vr=vq@R.T;J=lambda r:np.column_stack([r[:,1],-r[:,0]])
   delta=field(q0+ur,v0+vr+Y[k,5]*J(ur))[0]-field(q0,v0)[0]-2*Y[k,5]*J(vr)-rhs[5]*J(ur)+Y[k,5]**2*ur
   nonlinear_bound=max(nonlinear_bound,float(np.linalg.norm(delta,axis=1).max()))
 assert mxstrain<1e-5 and minrim>0
 summary=json.loads(str(f['summary']));summary.update(label=label,method='linear viscoelastic Legendre Ritz about volume-integrated rigid motion',polynomial_order=p,elastic_modes=len(lam),dt=dt,mu_over_rho=MU,muv_over_rho=MUV,relax_seconds=RELAX,density_kg_m3=RHO,max_displacement_m=mxdisp,max_principal_strain=mxstrain,max_elastic_velocity_m_s=mxv,nonrigid_v_rms_final=float(np.linalg.norm(state[-1,:,1])),heat_specific_final=float(heat[-1].sum()),heat_clipping_sum=clip,neglected_acceleration_residual_max=nonlinear_bound,rim_clearance=minrim,elastic_wall_seconds=time.perf_counter()-started)
 dest=HERE/'results'/f'hard_{label}_p{p}_dt{round(1/dt)}';dest.mkdir(parents=True,exist_ok=True)
 with h5py.File(dest/'simulation.h5','w') as h:
  h.attrs['schema']='portal-solid-si-linear-modal-1';h.attrs['summary_json']=json.dumps(summary);h.attrs['units']='m,s,kg; specific moduli and energies per kg; c=299792458 m/s, Newtonian limit used with a checked small-strain expansion'
  for key,data in dict(t=ts,rigid_state=Y,elastic_state=state,modal_heat=heat,stiffness_eigenvalues=lam,eigenvectors=U,modal_force=F).items():h.create_dataset(key,data=data,compression='lzf',shuffle=True)
  h.attrs['state_definition']='rigid_state=(Cx,Cs,Vx,Vs,theta,omega); elastic_state[...,0:3]=(amplitude,velocity,Maxwell relaxation amplitude); modal_heat is dissipated specific energy per mode'
 (dest/'summary.json').write_text(json.dumps(summary,indent=2));(dest/'diagnostics.json').write_text(json.dumps(rows,indent=2));print('ELASTIC COMPLETE',json.dumps(summary),flush=True);return summary
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--p',type=int,default=16);ap.add_argument('--dt',type=float,default=1/120);ap.add_argument('--cases',default='near,center,far');args=ap.parse_args()
 for label,offset in [('near',-1),('center',0),('far',1)]:
  if label in args.cases.split(','):run(label,offset,args.p,args.dt)
