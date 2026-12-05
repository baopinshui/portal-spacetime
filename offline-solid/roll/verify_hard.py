"""Independent 3-D quadrature checks of stiffness, load and symmetries."""
import json,numpy as np
from numpy.polynomial.legendre import leggauss
from hard import HERE,H,OMEGA,INERTIA,modes,segments,switch,force,fields,averages
p=4;lam,U,ids=modes(p);rng=np.random.default_rng(314159)
g,w=leggauss(p+3);C=.07;V=-.5;z,wz=segments(C,p+4)
x,y,zz=np.meshgrid(H*g,H*g,z,indexing='ij');A=np.stack([x,y,zz],-1).reshape(-1,3)
W=(w[:,None,None]*w[None,:,None]*wz[None,None,:]/4).ravel()
f,fp=switch(C+A[:,2]);F,Fp,FFp,_=averages(C);omega=OMEGA*F;wdot=OMEGA*Fp*V;Cdd=OMEGA**2*INERTIA*(FFp-F*Fp)
K=np.column_stack([A[:,1],-A[:,0],np.zeros(len(A))])
load=(OMEGA*fp*V-wdot)[:,None]*K
load[:,:2]+=(OMEGA*f-omega)[:,None]**2*A[:,:2]
load[:,2]=OMEGA*fp*(OMEGA*f-omega)*np.sum(A[:,:2]**2,axis=1)-Cdd
tests=[]
for _ in range(4):
    modal=rng.normal(size=len(lam));coef=(U@modal)[:,None]
    values,grad=fields(A,ids,coef,True);eps=.5*(grad[:,:,:,0]+grad[:,:,:,0].swapaxes(1,2))
    energy=2*np.einsum('i,ijk,ijk->',W,eps,eps);expected=np.dot(lam,modal**2)
    work=np.einsum('i,ij,ij->',W,values[:,:,0],load);analytic=np.dot(coef[:,0],force(C,V,p,ids))
    tests.append(dict(stiffness_relative_error=abs(energy/expected-1),force_projection_error=abs(work-analytic)))
net=np.einsum('i,ij->j',W,load);torque=np.einsum('i,ij->j',W,np.cross(A,load))
assert max(r['stiffness_relative_error'] for r in tests)<2e-12
assert max(r['force_projection_error'] for r in tests)<2e-13
assert abs(net).max()<2e-13 and abs(torque).max()<2e-13
out=dict(tests=tests,net_residual_force=net.tolist(),net_residual_torque=torque.tolist())
(HERE/'verify_hard.json').write_text(json.dumps(out,indent=2));print(out)
