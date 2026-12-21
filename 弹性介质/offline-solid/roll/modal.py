import numpy as np
from scipy.linalg import expm
MU=4.5e6;MUV=2.5e6;RELAX=.4;RHO=1000.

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
