"""Check total reduced energy including the elastic feedback and modal heat."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import pathlib,json
import numpy as np,h5py
from hard_rigid import quadrature,basis,field
from hard_elastic import reconstruct,MU,MUV
HERE=pathlib.Path(__file__).resolve().parent;out={}
for label in ['near','center','far']:
 with h5py.File(HERE/'results'/f'hard_{label}_p16_dt240'/'simulation.h5') as f:
  ids=np.arange(0,len(f['t']),48);Y=f['rigid_state'][ids];DY=f['rigid_first_order_correction'][ids];S=f['elastic_state'][ids];heat=f['modal_heat'][ids].sum(axis=1);U=f['eigenvectors'][:];lam=f['stiffness_eigenvalues'][:]
 E=[];Eleading=[]
 for y,dy,s,Q in zip(Y,DY,S,heat):
  A,W=quadrature(y[:2],y[4],18);coef=U@s[:,:2];u=reconstruct(A,coef[:,0],16);udot=reconstruct(A,coef[:,1],16)
  energy_elastic=.5*np.sum(lam*(MU*s[:,0]**2+MUV*(s[:,0]-s[:,2])**2))
  for yy,store in [(y+dy,E),(y,Eleading)]:
   R=basis(yy[4]);r=(A+u)@R.T;q=yy[:2]+r;v=yy[2:4]+udot@R.T+yy[5]*np.column_stack([r[:,1],-r[:,0]])
   energy=float(W@(.5*np.sum(v*v,axis=1)+field(q,v)[1])+energy_elastic+Q);store.append(energy)
 E=np.array(E);Eleading=np.array(Eleading)
 out[label]=dict(energy_J_kg_initial=float(E[0]),with_feedback_max_drift_J_kg=float(abs(E-E[0]).max()),without_feedback_max_drift_J_kg=float(abs(Eleading-Eleading[0]).max()),with_feedback_final_drift_J_kg=float(E[-1]-E[0]))
 assert out[label]['with_feedback_max_drift_J_kg']<1e-10
(HERE/'hard_energy_verification.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
