import numpy as np
from numpy import sin,cos,log,cross,diag,exp
from math import pi
rng=np.random.default_rng(21029)
U=diag([1,1,-1]);I=np.eye(3);E=np.array([0.,0.,1.]);merr={};samples=0
def compare(name,a,b):
 e=np.max(np.abs(a-b)/(1+np.maximum(np.abs(a),np.abs(b))))
 assert np.isfinite(e)
 merr[name]=max(merr.get(name,0.),e)
def evaluate(R,a,s,ph,t,face,J,acc,om,Lam,H):
 h=2*a/pi
 c=sin(s/h);b=a-h*cos(s/h);x=s/a
 w=.5+(15*x-10*x**3+3*x**5)/16; W=np.array([1-w,w]);dw=15/(16*a)*(1-x*x)**2
 er=np.array([cos(ph),sin(ph),0.]);ef=np.array([-sin(ph),cos(ph),0.])
 if face==0:
  r=R+b*cos(t)
  rho=r*er+s*sin(t)*E
  D=np.stack([c*cos(t)*er+sin(t)*E,-b*sin(t)*er+s*cos(t)*E,r*ef],axis=1)
  Z=D.copy();Z[:,1]+=(b*c-s)*cos(t)*E
  gam=diag([1,b*b,r*r]);si=0
 else:
  rho=R*abs(cos(t))*er+face*s*E
  Z=D=diag([1.,1.,float(face)]);gam=I;si=2
 alpha=W@np.array([j@v*l for j,v,l in zip(J,acc,Lam)])
 omega=W@np.array([np.linalg.det(j)*j@v*l for j,v,l in zip(J,om,Lam)])
 f=exp(W@log(Lam));Hbar=W@H
 N=1+alpha@rho;ww=cross(omega,rho)+Hbar*rho;B=ww@Z;gi=np.linalg.inv(gam);be=gi@B
 G0=np.zeros((4,4));G0[0,0]=-N**2+B@be;G0[0,1:]=G0[1:,0]=B;G0[1:,1:]=gam
 G=G0*f*f;A=-np.eye(4)[si+1]*dw*log(Lam[1]/Lam[0])
 F=-(H[1]-H[0])*dw*np.outer(np.eye(4)[0],np.eye(4)[si+1]);F-=F.T
 inv=np.zeros((4,4));inv[1:,1:]=gi;v=np.r_[-1.,be];inv-=np.outer(v,v)/(N*N)
 compare('inverse',G@inv/(f*f),np.eye(4));compare('determinant',np.linalg.det(G),-f**8*N*N*np.linalg.det(gam))
 if abs(x)==1:
  i=int(x>0);j=J[i];l=Lam[i];Y=l*j.T@rho
  M=np.zeros((4,4));M[0,0]=l*(1+acc[i]@Y);M[1:,1:]=l*j.T@D
  M[1:,0]=l*cross(om[i],Y)+H[i]*Y
  compare('external',M.T@diag([-1,1,1,1])@M,G)
 return G,A,F,G0,f
for face in [-1,0,1]:
 for k in range(240):
  a=rng.uniform(.02,.48);R=rng.uniform(1,4);s=a*([-1,1][k%2] if k%3!=2 else rng.uniform(-1,1))
  ph,t=rng.uniform(-pi,pi),rng.uniform(-pi/2,pi/2)
  j=[]
  for sg in [-1,1]:
   p=rng.uniform(-pi,pi);h=rng.choice([-1,1]);j.append(np.array([[cos(p),-sin(p)*h,0.],[sin(p),cos(p)*h,0.],[0.,0.,sg]]))
  J=np.array(j);A,O,H=rng.uniform(-.052,.052,(3,2,3));H=H[:,0];L=rng.uniform(.25,2,2)
  g,c,z,b,f=evaluate(R,a,s,ph,t,face,J,A,O,L,H)
  gp,cp,zp,bp,fp=evaluate(R,a,-s,ph,t,face,U@J[::-1],A[::-1],O[::-1],L[::-1],H[::-1])
  T=diag([1,1,1,-1]) if face else diag([1,-1,1,1])
  compare('exchange g',T@gp@T,g);compare('exchange A',T@cp,c);compare('exchange F',T@zp@T,z)
  k0=rng.uniform(.2,5)
  gp,cp,zp,bp,fp=evaluate(k0*R,k0*a,k0*s,ph,t,face,J,A,O,L/k0,H/k0)
  T=diag([k0]*4) if face else diag([k0,k0,1.,1.])
  compare('reference g',T@gp@T,g);compare('reference A',T@cp,c);compare('reference F',T@zp@T,z)
  fac=rng.uniform(.28,2,2)
  gp,cp,zp,bp,fp=evaluate(R,a,s,ph,t,face,J,A/fac[:,None],O/fac[:,None],L*fac,H)
  compare('independent similarity g0',bp,b);compare('independent similarity F',zp,z)
  samples+=1
print('Tests on faces and rim',samples)
for n,e in merr.items():print(n,round(e/1e-16,2),'x10^-16')
assert max(merr.values())<5e-13
