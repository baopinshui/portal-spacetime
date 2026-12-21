"""Lab simultaneity for the exterior of the equal and opposite gate pair.

T is a coordinate, continued from the lab time and its initial derivative
on each stationary label. There is no preferred inertial frame inside a
curved collar. In the solid we use its regular comoving meridian.
"""
from pathlib import Path
import numpy as np
import os,time,json
import impact_bridge_exterior_map as mp
from impact_stationary_flow import Frame
from impact_bridge import Rim
from impact_bridge_grid import Collar
from impact_stationary_solid import clock
from impact_geometry import _meridian
from numba import njit,prange
from spacelike_planar_cache import retime

def basis():
    c=clock(core=.009,shoulder=.129,inner=.43,outer=1.67,ramp=.32)
    r=Rim(slicing=c)
    grid=Collar(r,n=16,nz=168,guard=22,s=0.)
    frame=Frame(grid,0.)
    frame.inertial=1.;frame.single_bank=True;frame.axial_ramp=.30
    return frame

def position(f,k,x):
    r=f.rim
    N=len(x)
    side=np.zeros(N)
    P=x.copy()
    J=np.broadcast_to(np.eye(3),(N,3,3)).copy()
    polar=np.zeros(N,bool)
    if k==0:
        az=f.grid.basis[3,3]/r.pair.R
        X=x@f.grid.basis[1:,1:]
        phi=x[:,2]*az
        s,c=np.sin(phi),np.cos(phi)
        _,rho,xi,ok=r.meridian(X)
        side=np.sign(x[:,0])
        P[:,0]=rho[:,0]*c
        P[:,1]=rho[:,0]*s
        P[:,2]=xi[:,0]
        J[:,0,:2]=rho[:,1:3]*c[:,None]
        J[:,1,:2]=rho[:,1:3]*s[:,None]
        J[:,0,2]=-P[:,1]*az;J[:,1,2]=P[:,0]*az
        J[:,2,:2]=xi[:,1:3];J[:,2,2]=0.
        polar=(abs(x[:,0])<.3)&(abs(x[:,1])<.3)
        assert not np.any((~ok)&~polar)
    elif k in (1,2):
        side=np.where(x[:,2]>=0.,1.,-1.)*(1 if k==2 else -1)
    local=P.copy()
    if k!=3:
        P[:,0]+=side
        p=r.pair
        P[:,2]+=side*mp.W(r,0.,P[:,1])
        J[:,2]+=(side*(-p.v*p.gamma**2)*r.slicing.profile(P[:,1])[1])[:,None]*J[:,1]
    return P,J,side,local,polar

def mapping(f,P):
    r=f.rim
    X,Y,w=P.T
    (T,Z),A,_,_=mp.jets(r,0.,w,Y,X)
    U=f._axial(0.,Y,w,0.,X)[0]
    ts=A[:,0,0]+U*A[:,0,3]
    zs=A[:,3,0]+U*A[:,3,3]
    wt=mp.bridge._outer_blend(abs(Y),2.3,1.)[0]
    return T,Z,A,np.stack([ts+(r.pair.gamma-ts)*wt,zs*(1.-wt)],axis=-1)

def data(f,k,x):
    r=f.rim;p=r.pair
    P,J,side,local,polar=position(f,k,x)
    T,Z,A,speeds=mapping(f,P)
    grad=np.empty((len(P),2,3))
    for ax in range(3):
        eps=np.eye(3)[ax]*1.e-5
        grad[:,:,ax]=(mapping(f,P+eps)[3]-mapping(f,P-eps)[3])/2.e-5
    grad=grad@J
    offset=(r.atlas.at_contact-T)/p.gamma
    dO=-np.einsum('ni,nij->nj',A[:,0,1:],J)/p.gamma
    den=speeds[:,0]/p.gamma
    dD=grad[:,0]/p.gamma
    z0=np.einsum('ni,nij->nj',A[:,3,1:],J)
    dT=-p.gamma*dO
    dTs=grad[:,0].copy()
    Ts=speeds[:,0].copy()
    # The laboratory chart ends before the polar core. The orthogonal
    # rest-frame meridian B(x) sin(theta) continues the time function
    # there and agrees with the actual axial height on its outer rim.
    if k==0:
        ii=polar
        ax,th=x[ii,:2].T/r.h
        B=.3-r.h*np.cos(ax)
        u=B*np.sin(th)
        gu=np.c_[np.sin(ax)*np.sin(th),B*np.cos(th)/r.h,np.zeros(len(u))]
        profile=mp.profile(r,u)
        H,dH,_=r.slicing.profile(P[ii,1])
        offset[ii]=-H+p.v*profile[:,0]
        dO[ii]=-dH[:,None]*J[ii,1]+(p.v*profile[:,1])[:,None]*gu
        den[ii]=1.
        dD[ii]=0.
    # Only an X-dependent axial flow changes the prior flat distance.
    # In the regular collar the cold reference stays fixed unless the
    # incoming axial flow moves it with respect to its material bank.
    return dict(offset=offset,den=den,dO=dO,dD=dD,z0=z0,zs=speeds[:,1],dzs=grad[:,1],dT=dT,dTs=dTs,Ts=Ts,
                x0=J[:,0],y0=J[:,1],pos=P,Z=Z,side=side,local=local,polar=polar)

def base(root):
    folder=root/'spacetime'
    f=basis()
    tmax=json.loads((folder/'times.json').read_text())[-1][1]
    geom=np.load(folder/'geom.npz')
    print('lab',f.rim.atlas.at_contact,f.rim.pair.contact,flush=True)
    parts=[]
    for k in range(4):
        a=geom[f'x{k}']
        chunks=[data(f,k,a[i:i+12000]) for i in range(0,len(a),12000)]
        block={key:np.concatenate([b[key] for b in chunks]) for key in chunks[0]}
        parts.append(block)
        print(k,'offset',block['offset'].min(),block['offset'].max(),'rate',block['den'].min(),block['den'].max(),
              'limit',np.min(tmax*block['den']-block['offset']),flush=True)
    D={key:np.concatenate([b[key] for b in parts]) for key in parts[0]}
    D['counts']=np.array([len(b['offset']) for b in parts])
    np.savez(folder/'lab.npz',**D)
    return D

def unpack(g):
    G=np.empty(g.shape[:-1]+(4,4),float)
    i,j=np.triu_indices(4);G[...,i,j]=G[...,j,i]=g
    return G

def audit(root,D):
    folder=root/'spacetime'
    ts=[x[1] for x in json.loads((folder/'times.json').read_text())]
    end=np.min(D['den']*ts[-1]-D['offset'])
    print('end',end,flush=True)
    for j in (0,100,15,35,55,75,85,95):
        if not (folder/f'{j:04d}.npy').exists():continue
        t=ts[j]
        dt=(D['dO']-t*D['dD'])/D['den'][:,None]
        a=retime(unpack(np.load(folder/f'{j:04d}.npy')),dt)
        det=np.linalg.det(a)
        use=D['den']*t-D['offset']<=end+.002
        print(j, np.count_nonzero(det<=0),np.sum(use&(det<=0)),np.min(det[use]),D['pos'][np.argmin(np.where(use,det,np.inf))],flush=True)

if __name__=='__main__':
    w=Path(os.environ['W'])
    D=base(w)
    audit(w,D)
