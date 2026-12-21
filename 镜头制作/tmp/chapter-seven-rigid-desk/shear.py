"""Plane-stress shear test. Coordinates are x and height, normalized by specimen size."""
from pathlib import Path
import json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

w=Path(__file__).resolve().parent
N=32
nu=.42
lam=2*nu/(1-2*nu)  # shear modulus is the stress unit
traction=.115
levels=[0,.25,.5,.75,1.]
stiff_ratio=100
xx,zz=np.meshgrid(np.linspace(0,1,N+1),np.linspace(0,1,N+1))
X=np.stack((xx,zz),axis=-1).reshape(-1,2)
ind=np.arange(len(X)).reshape(N+1,N+1)
elements=np.stack([a.ravel() for a in (ind[:-1,:-1],ind[:-1,1:],ind[1:,1:],ind[1:,:-1])],axis=1)
edof=(2*elements[:,:,None]+np.arange(2)).reshape(-1,8)
row=np.repeat(edof,8,axis=1).ravel()
col=np.tile(edof,(1,8)).ravel()
free=np.flatnonzero(np.repeat(X[:,1]>0,2))
load=np.zeros_like(X)
np.add.at(load[:,0],ind[-1,:-1],.5/N)
np.add.at(load[:,0],ind[-1,1:],.5/N)
signs=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])

def gradients(points):
    return np.array([[(sx*(1+sz*z)*N/2,sz*(1+sx*x)*N/2) for sx,sz in signs] for x,z in points])

gradient=gradients(signs/np.sqrt(3))
corner=gradients(signs)
weight=1/(4*N*N)
I=np.eye(2)
eps=np.array([[0,1],[-1,0]])
det2=np.einsum('ik,jl->ijkl',eps,eps)
linear=np.einsum('ik,jl->ijkl',I,I)

def field(u,dN):
    F=I+np.einsum('eai,qaj->eqij',u[elements],dN)
    j=np.linalg.det(F)
    # Minimize the 3D compressible neo-Hookean energy over thickness stretch.
    a=1+lam*j*j
    thickness=(lam*j+np.sqrt((lam*j)**2+4*a))/(2*a)
    return F,j,thickness

def system(u,t,tangent=True):
    F,j,h=field(u,gradient)
    C=np.stack([F[...,1,1],-F[...,1,0],-F[...,0,1],F[...,0,0]],axis=-1).reshape(F.shape)
    b=lam*(j*h*h-h)-1/j
    P=F+b[...,None,None]*C
    r=-t*load.copy()
    np.add.at(r,elements,weight*np.einsum('eqij,qaj->eai',P,gradient))
    if not tangent:return r
    dh=lam*(h-2*j*h*h)/(2*(1+lam*j*j)*h-lam*j)
    db=lam*h*h+1/j**2+lam*(2*j*h-1)*dh
    A=linear+b[...,None,None,None,None]*det2+np.einsum('eq,eqij,eqkl->eqijkl',db,C,C)
    K=weight*np.einsum('qaj,eqijkl,qbl->eaibk',gradient,A,gradient,optimize=True)
    mat=coo_matrix((K.ravel(),(row,col)),shape=(u.size,u.size)).tocsr()
    return r,mat

def sample(u):
    F,j,h=field(u,corner)
    # Recover a continuous displayed field by averaging the incident corner samples.
    gamma=(F[...,0,0]*F[...,0,1]+F[...,1,0]*F[...,1,1])
    g=np.zeros(len(X));th=np.zeros(len(X));count=np.zeros(len(X))
    for out,value in [(g,gamma),(th,h),(count,np.ones_like(gamma))]:
        np.add.at(out,elements,value)
    return np.c_[u,g/count,th/count],float(j.min())

def solve():
    u=np.zeros_like(X);cache={};audit={}
    for t in sorted({round(traction*l/r,9) for l in levels for r in (1,stiff_ratio)}):
        for it in range(12):
            r,k=system(u,t)
            residual=np.linalg.norm(r.ravel()[free])
            if residual<2e-10:break
            u.ravel()[free]+=spsolve(k[free][:,free],-r.ravel()[free])
        else:raise ValueError((t,residual))
        a,jfloor=sample(u);assert jfloor>0
        reaction=r[ind[0]].sum(axis=0)
        assert abs(reaction[0]+t)<1e-7 and abs(reaction[1])<1e-7
        assert np.max(abs(u[ind[0]]))==0
        cache[t]=np.round(a,7).ravel().tolist()
        audit[t]=dict(residual=residual,baseReaction=reaction.tolist(),minAreaRatio=jfloor,
                      topMeanShift=float(u[ind[-1],0].mean()),peakShear=float(abs(a[:,2]).max()))
    groups=[[cache[round(traction*l/r,9)] for l in levels] for r in (stiff_ratio,1)]
    peak=max(v['peakShear'] for v in audit.values())
    (w/'shear.json').write_text(json.dumps(dict(n=N,states=groups,peak=peak),separators=(',',':')),'utf8')
    (w/'shear-audit.json').write_text(json.dumps(audit,indent=2),'utf8')
    print('stiff',audit[round(traction/stiff_ratio,9)],'soft',audit[traction])

if __name__=='__main__':solve()
