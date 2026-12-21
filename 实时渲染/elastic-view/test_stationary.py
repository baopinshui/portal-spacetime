"""Check specialized face equations against complex-step Hamilton derivatives."""
import json,pathlib
import numpy as np
rng=np.random.default_rng(548219)
worst=0.
for c in [1.,3.,1000.,299792458.]:
 beta=.4/c;gamma=1/np.sqrt(1-beta*beta);a0=-(gamma*beta)**2/3;w0=-gamma*gamma*beta/3
 for chart in [1,2]:
  sg=1 if chart==1 else -1
  def pieces(z):
   s=z[3];S=np.sin(s/.12);C=np.cos(s/.12);b=.3-.12*C;u=(s+np.pi*.12/2)/(np.pi*.12);f=u**3*(10+u*(-15+6*u));df=30*u*u*(1-u)**2/(np.pi*.12);a=f*a0;w=f*w0;L=1+a*z[1];B=np.array([w*sg*b,0,-sg*S*w*z[1]]);N2=L*L-w*w*z[1]*z[1]*C*C
   return S,C,b,a,w,L,B,N2,df
  def H(z,p):
   *_,B,N2,df=pieces(z);return .5*(np.dot(p[1:],p[1:])-(-p[0]+np.dot(B,p[1:]))**2/N2)
  for _ in range(500):
   z=np.array([rng.uniform(-5,5),rng.uniform(-1.9,1.9),rng.uniform(-1.9,1.9),rng.uniform(-.18,.18)]);p=rng.normal(size=4)
   S,C,b,a,w,L,B,N2,df=pieces(z);kt=(np.dot(B,p[1:])-p[0])/N2;v=p[1:]-B*kt;Kz=-w*z[1]*kt+sg*S*v[2];wp=df*w0
   dz=np.r_[kt,v];dp=np.array([0,-kt*w*Kz-L*a*kt*kt,0,kt*(p[1]*(w*sg*S+wp*sg*b)-Kz*wp*z[1])-L*kt*kt*df*a0*z[1]-kt*w*z[1]*sg*(C/.12)*v[2]])
   exactz=[];exactp=[]
   for j in range(4):
    step=np.zeros(4,dtype=complex);step[j]=1e-20j;exactz.append(H(z,p+step).imag/1e-20);exactp.append(-H(z+step,p).imag/1e-20)
   err=max(np.max(np.abs(dz-exactz)),np.max(np.abs(dp-exactp)))/max(1,np.max(np.abs(dz)),np.max(np.abs(dp)))
   worst=max(worst,err);assert err<2e-13,(c,chart,err)
report={'samples':4000,'lightSpeeds':[1,3,1000,299792458],'maxScaledError':worst,'reference':'complex-step derivatives of the Hamiltonian; conserved p_t and p_y'}
(pathlib.Path(__file__).parent/'stationary-verification.json').write_text(json.dumps(report,indent=2));print(report)
