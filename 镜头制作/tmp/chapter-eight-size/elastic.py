"""Plane-stress triangles. Units L=1 m, speed=30 m/s, rho=1000 kg/m^3.
The illustrative local field is specified by the dust congruence:
s=t+Y, y=s, x=X w(s). Thus a_y=0, a_x=x w''/w.
The two lips enclose the whole force region. Both have w'=w''=0.
"""
from pathlib import Path
import numpy as np
a=-.55
b=1.10
delta=.40
def dust(u):
 z=np.clip((u-a)/b,0,1)
 w=1-delta*z**3*(10-15*z+6*z*z)
 return w,u
def advance(N,step,save):
 from scipy import sparse as sp
 from scipy.sparse.linalg import factorized
 # Node grid with alternating diagonals, lumped mass.
 h=1/N
 pts=np.stack(np.meshgrid(*[np.linspace(-.5,.5,N+1)]*2),axis=-1).reshape(-1,2)
 id=np.arange(len(pts)).reshape(N+1,N+1)
 cells=np.stack([id[:-1,:-1],id[:-1,1:],id[1:,1:],id[1:,:-1]],-1)
 cells[::2,1::2]=np.roll(cells[::2,1::2],1,-1)
 cells[1::2,::2]=np.roll(cells[1::2,::2],1,-1)
 tri=cells.reshape(-1,4)[:,[0,1,2,2,3,0]].reshape(-1,3)
 # Plane stress, isotropic linear solid, Kelvin-Voigt loss.
 E=12.;nu=.31;tau=.043
 D=E/(1-nu**2)*np.array([[1,nu,0],[nu,1,0],[0,0,(1-nu)*.5]])
 P=pts[tri];A=h*h/2
 G=(np.roll(P,-1,axis=1)-np.roll(P,1,axis=1))/(2*A)
 B=np.zeros((len(tri),3,6))
 B[:,0,::2]=B[:,2,1::2]=G[:,:,1]
 B[:,1,1::2]=B[:,2,::2]=-G[:,:,0]
 ed=(tri[:,:,None]*2+[0,1]).reshape(-1,6)
 I,J=np.broadcast_arrays(ed[:,:,None],ed[:,None,:])
 K=sp.coo_matrix(((A*B.transpose(0,2,1)@D@B).ravel(),(I.ravel(),J.ravel())),shape=[pts.size]*2).tocsc()
 M=np.repeat(np.bincount(tri.ravel())*A/3,2)
 # midpoint update; solve for mean velocity, fixed dt.
 dt=1/step
 solve=factorized(sp.diags(M,format='csc')+(dt*.5*tau+.25*dt*dt)*K)
 u=pts.copy();u[:,1]-=1.16
 v=np.zeros_like(u);v[:,1]=1.
 hist=[];stress=[];t0=-1.16
 for j in range(3*step+1):
    if j%(step//300)==0:
        # Total Cauchy stress including the viscous term.
        ev=(B@(u-pts+tau*v).ravel()[ed][...,None])[:,:,0]
        sx,sy,xy=(ev@D.T).T
        vm=np.sqrt(sx*sx+sy*sy-sx*sy+3*xy*xy)*900 # kPa
        avg=np.bincount(tri.ravel(),weights=np.repeat(vm,3))/np.bincount(tri.ravel())
        hist.append(u.copy());stress.append(avg)
    p=u+.5*dt*v
    z=np.clip((p[:,1]-a)/b,0,1)
    w=1-delta*z**3*(10-15*z+6*z*z)
    f=np.empty_like(u)
    f[:,0]=p[:,0]*(-60*delta/b**2*z*(1-z)*(1-2*z))/w
    f[:,1]=0.
    mean=solve(M*(v.ravel()+.5*dt*f.ravel())-.5*dt*(K@(u-pts).ravel())).reshape(-1,2)
    u+=dt*mean;v=2*mean-v
 p=np.asarray(hist);s=np.asarray(stress)
 length=(p.reshape(len(p),N+1,N+1,2)[:,:,-1,0]-p.reshape(len(p),N+1,N+1,2)[:,:,0,0])
 print(N,step,'max kPa',s.max(),'width range',length.min(),length.max(),'exit',np.mean(length[-1]),'sym',np.max(abs(p.reshape(len(p),N+1,N+1,2)[:,:,:,0]+p.reshape(len(p),N+1,N+1,2)[:,:,::-1,0])))
 print('centres, stresses, widths',np.round(np.array([[t0+i/300,p[i,:,1].mean(),s[i].max(),length[i].min(),length[i].max()] for i in range(0,901,90)]),4))
 assert np.isfinite(s).all()
 if save:np.savez(Path(__file__).with_name('solid.npz'),p=p,s=s,tri=tri,ref=pts)
if __name__=='__main__':
 advance(16,600,False)
 advance(32,1200,True)
