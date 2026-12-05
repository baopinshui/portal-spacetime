"""Leading rigid motion for a weakly strained solid in the Newtonian metric limit.
All force integrals are over the volume; planar symmetry removes the trivial y
integral. Quadrature is split exactly at both moving throat interfaces.
"""
import pathlib,json,time
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.integrate import solve_ivp
HERE=pathlib.Path(__file__).resolve().parent
H=.44;L=np.pi*.12/2;D=3.;V=.4;OM=V/D;I=2*H*H/3
_gauss={}
def gauss(n):
 if n not in _gauss:_gauss[n]=leggauss(n)
 return _gauss[n]
def basis(theta):
 c=np.cos(theta);s=np.sin(theta);return np.array([[c,-s],[-s,-c]])
def field(q,v):
 x=q[:,0];s=q[:,1];z=np.clip((s+L)/(2*L),0,1);f=z**3*(10+z*(-15+6*z));df=30*z*z*(1-z)**2/(2*L)
 inside=np.abs(s)<L;S=np.sin(np.clip(s/.12,-np.pi/2,np.pi/2));C=np.cos(np.clip(s/.12,-np.pi/2,np.pi/2));C=np.where(inside,C,0.)
 b=np.where(inside,.3-.12*C,np.where(s>=L,.3+s-L,.3-s-L));bp=S;bpp=C/.12;c2=C*C;dc2=-2*C*S/.12
 a=-V*V/D*f;ad=-V*V/D*df;w=-OM*f;wd=-OM*df
 beta=np.column_stack([w*b,-w*x*bp]);bx_s=wd*b+w*bp;bz_x=-w*bp;bz_s=-x*(wd*bp+w*bpp)
 gradx=a-w*w*x*c2;grads=ad*x-w*wd*x*x*c2-.5*w*w*x*x*dc2
 force=np.column_stack([bz_x*beta[:,1]-gradx+(bz_x-bx_s)*v[:,1],bx_s*beta[:,0]+bz_s*beta[:,1]-grads+(bx_s-bz_x)*v[:,0]])
 potential=a*x-.5*w*w*x*x*c2-.5*np.sum(beta*beta,axis=1)
 return force,potential
def quadrature(center,theta,n=10):
 B=basis(theta);coef=B[1];inner=int(np.argmax(abs(coef)));outer=1-inner;a=coef[outer];b=coef[inner]
 cuts=[-H,H]
 if abs(a)>1e-14:
  for level in [-L,L]:
   for corner in [-H,H]:
    r=(level-center[1]-b*corner)/a
    if -H<r<H:cuts.append(r)
 cuts=np.array(sorted(cuts));g,w=gauss(n)
 ox=((cuts[:-1]+cuts[1:])[:,None]/2+(cuts[1:]-cuts[:-1])[:,None]/2*g).ravel();ow=((cuts[1:]-cuts[:-1])[:,None]/2*w).ravel()
 edges=np.column_stack([np.full(len(ox),-H),np.clip((-L-center[1]-a*ox)/b,-H,H),np.clip((L-center[1]-a*ox)/b,-H,H),np.full(len(ox),H)]);edges.sort(axis=1)
 lo=edges[:,:-1];hi=edges[:,1:];ix=((lo+hi)[...,None]/2+(hi-lo)[...,None]/2*g).ravel();weights=(ow[:,None,None]*(hi-lo)[...,None]/2*w).ravel()/(2*H)**2
 A=np.empty((len(ix),2));A[:,inner]=ix;A[:,outer]=np.broadcast_to(ox[:,None,None],(len(ox),3,n)).ravel()
 mask=weights>0;return A[mask],weights[mask]
def evaluate(y,n=10,return_load=False):
 C=y[:2];vel=y[2:4];theta,omega=y[4:];B=basis(theta);A,W=quadrature(C,theta,n);r=A@B.T;q=C+r;v=vel+omega*np.column_stack([r[:,1],-r[:,0]])
 f,pot=field(q,v);acc=W@f;alpha=W@(r[:,1]*f[:,0]-r[:,0]*f[:,1])/I
 rhs=np.r_[vel,acc,omega,alpha]
 if return_load:
  inertial=acc+alpha*np.column_stack([r[:,1],-r[:,0]])-omega*omega*r
  return rhs,A,W,(f-inertial)@B,float(.5*vel@vel+.5*I*omega**2+W@pot)
 return rhs
def initial(offset):
 t=-6.;theta=OM*t;c=np.cos(theta);s=np.sin(theta)
 return np.array([c*(D+offset)-D,L-.3-s*(D+offset),-OM*s*(D+offset),-OM*c*(D+offset),theta,OM])
def solve(offset,n=10,dt=1/120):
 wall=time.perf_counter();y0=initial(offset);sol=solve_ivp(lambda t,y:evaluate(y,n),[-6,8],y0,method='DOP853',rtol=2e-11,atol=2e-12,max_step=.05,dense_output=True)
 assert sol.success
 ts=np.linspace(-6,48,round(54/dt)+1);Y=sol.sol(np.minimum(ts,8)).T;after=ts>8;Y[after,:2]+=(ts[after,None]-8)*Y[after,2:4];Y[after,4]+=(ts[after]-8)*Y[after,5]
 corners=np.array([[-H,-H],[-H,H],[H,-H],[H,H]])
 assert (Y[-1,:2]+corners@basis(Y[-1,4]).T)[:,1].max()<-L
 energies=np.array([evaluate(y,n,True)[-1] for y in Y[::24]])
 summary=dict(offset=offset,quadrature_order=n,wall_seconds=time.perf_counter()-wall,center_velocity_chart=Y[-1,2:4].tolist(),omega_world=-float(Y[-1,5]),speed=float(np.linalg.norm(Y[-1,2:4])),energy_drift=float(np.ptp(energies)),rhs_evaluations=sol.nfev)
 return ts,Y,summary
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--order',type=int,default=10);args=ap.parse_args()
 for label,offset in [('near',-1),('center',0),('far',1)]:
  ts,Y,s=solve(offset,args.order);dest=HERE/'results'/f'hard_{label}_rigid_q{args.order}';dest.mkdir(parents=True,exist_ok=True)
  np.savez_compressed(dest/'trajectory.npz',t=ts,y=Y);(dest/'summary.json').write_text(json.dumps(s,indent=2));print(json.dumps(s),flush=True)
