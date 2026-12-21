"""Stationary Schwarzschild tail in the production generalized harmonic gauge.

Use a vacuum patch of either end. In Cartesian harmonic coordinates let
r = R_areal - m, r>m. Then g_TT=-(r-m)/(r+m), g_rr=(r+m)/(r-m),
g_OmegaOmega=(r+m)^2. In particular, the harmonic equation for each
Cartesian coordinate r*n^i is d((r^2-m^2) d(r)/dr)/dr - 2r = 0.
The background is flat on each test patch. Under a common chart change
g^ab(Gamma-Gamma_bar)^k_ab stays zero since this is a vector.

The data are used ONLY as a stencil-level exact vacuum solution. There
is no assumption that this monopole matches the actual elastic matter
or that it would remain stationary when the entire portal is evolved.
Only points away from the matter, outer edges and C1 seams are compared.
"""
import json
from pathlib import Path

import numpy as np
from geometry import L, _flat, metric
from far_chart import validate
from test_gravity import _connection, _residual

D = 2*np.pi/.18
MASS = .8
BASE = 12


def grid(n):
    # Same physical points under 2:1 refinement, uniform through the
    # four-neighbour matter region, cubic grading on each outer side.
    u = (np.arange(5*n+1)-2.5*n)*(np.pi/n)
    return u+.1*np.sign(u)*np.maximum(abs(u)-2*L,0.)**3


def exterior(x,y,D,m):
    """Return g - gbar (unpacked) on vacuum patches, zero inside the rim."""
    x,y = np.broadcast_arrays(x,y)
    shape=x.shape
    x,y=x.ravel(),y.ravel()
    r=np.hypot(D+abs(x)*np.cos(y),x*np.sin(y))
    dr=np.zeros((3,x.size))
    dr[0]=np.sign(x)*(abs(x)+D*np.cos(y))/r
    dr[1]=-D*abs(x)*np.sin(y)/r
    face=abs(y)>L
    a=x[face]
    t=abs(y[face])-L
    b=np.where(abs(a)>L,abs(a),L-np.cos(a))
    bx=np.where(abs(a)>L,np.sign(a),np.sin(a))
    bxx=np.where(abs(a)>L,0.,np.cos(a))
    A,Ax,At,_,_,_,B,Bx,Bt,*_=_flat(a,t,b,bx,bxx)
    r[face]=np.hypot(A,D-B)
    dr[0,face]=(A*Ax-(D-B)*Bx)/r[face]
    dr[1,face]=np.sign(y[face])*(A*At-(D-B)*Bt)/r[face]
    if np.any(r<=abs(m)):
        raise ValueError('test patch is not outside the harmonic-coordinate horizon')
    g,_=metric(x,y,D)
    q=m/r
    h=np.zeros_like(g)
    h[0,0]=2*q/(1.+q)
    # (1+q)/(1-q) - (1+q)^2 = q^2 (1+q)/(1-q).
    h[1:,1:]=q*(2.+q)*g[1:,1:]+q*q*(1.+q)/(1.-q)*dr[:,None]*dr[None,:]
    h[:,:,(abs(x)<=L)&(abs(y)<=L)]=0.
    return h.reshape(4,4,*shape)


def selected(n):
    u=grid(BASE)
    x,y=np.meshgrid(u,u,indexing='ij')
    take=(np.maximum(abs(x),abs(y))>=2*L+.05)
    take&=(abs(abs(x)-L)>.65)&(abs(abs(y)-L)>.65)
    take[[0,-1],:]=False
    take[:,[0,-1]]=False
    i,j=np.where(take)
    a,b=i*(n//BASE),j*(n//BASE)
    np.testing.assert_allclose(grid(n)[a],u[i])
    np.testing.assert_allclose(grid(n)[b],u[j])
    return a,b


def spatial_stencil(u,h):
    a,b=selected((len(u)-1)//5)
    G,P=metric(u[:,None],u[None,:],D)
    g=G[:,:,a,b].transpose(2,0,1)
    p=np.zeros((len(a),4,4,4))
    q=np.zeros((len(a),4,4,4,4))
    p[:,1:3]=P[:,:,:,a,b].transpose(3,0,1,2)
    grad,hess=np.zeros_like(p),np.zeros_like(q)
    basis=[]
    for i,idx in enumerate((a,b),1):
        left=u[idx]-u[idx-1]
        right=u[idx+1]-u[idx]
        first=(-right/(left*(left+right)),(right-left)/(left*right),left/(right*(left+right)))
        second=(2/(left*(left+right)),-2/(right*left),2/(right*(left+right)))
        basis.append(first)
        for j,(d,d2) in enumerate(zip(first,second),-1):
            x,y=(a+j,b) if i==1 else (a,b+j)
            v=h[:,:,x,y].transpose(2,0,1)
            grad[:,i]+=d[:,None,None]*v
            hess[:,i,i]+=d2[:,None,None]*v
            q[:,i,1:3]+=d[:,None,None,None]*P[:,:,:,x,y].transpose(3,0,1,2)
    for i,du in enumerate(basis[0],-1):
        for j,dv in enumerate(basis[1],-1):
            hess[:,1,2]+=(du*dv)[:,None,None]*h[:,:,a+i,b+j].transpose(2,0,1)
    hess[:,2,1]=hess[:,1,2]
    q=.5*(q+q.swapaxes(1,2))
    return g,p,q,g+h[:,:,a,b].transpose(2,0,1),p+grad,q+hess


def residuals(n,gpu):
    u=grid(n)
    validate(u[-1],u[-1],D)
    h=exterior(u[:,None],u[None,:],D,MASS)
    a,b=selected(n)
    g0,p0,q0,g,p,q=spatial_stencil(u,h)
    _,_,A0,dA0,R0=_connection(g0,p0,q0)
    inv,_,_,_,ric=_connection(g,p,q)
    err,gauge=_residual(g,p,q,np.zeros_like(g),(A0,dA0,R0),.5)
    acc=2.*err/inv[:,0,0,None,None]
    # Far from the rim, a coordinate component with two azimuthal or
    # meridian indices need not be of order unity even on the background.
    frame=np.linalg.inv(g0)
    frame[:,0,0]=1.
    def frame_rms(a):
        # Frobenius norm in the static reference tetrad. Report RMS per
        # grid point, with symmetric off-diagonal components counted twice.
        b=frame@a
        return float(np.sqrt(np.mean(np.einsum('nij,nji->n',b,b))))
    I,J=np.triu_indices(4)
    acc=acc[:,I,J]
    def rms(v):
        return float(np.sqrt(np.mean(v*v)))
    row=dict(n=n,mesh=[len(u),len(u),6],points=len(a),ricci=rms(ric[:,I,J]),
             gauge=rms(gauge),accel=rms(acc),frame_ricci=frame_rms(ric),
             frame_deviation=frame_rms(g-g0))
    if gpu:
        from solver import Solver,Config,Mesh
        c=Config(sx=n,sy=n,nz=6,mode=0,pad=1.,amp=0.)
        mesh=Mesh(c)
        mesh.adapt(u.copy(),u.copy())
        s=Solver(c,mesh=mesh,cut=True)
        field=np.zeros(s.U.shape)
        field[:10]=h[I,J,:,:,None]
        s.U.set(field)
        s.stage(check=True)
        s._check('Schwarzschild harmonic vacuum')
        rhs=s.Gacc.get()[10:]/s.dt
        gpu_acc=rhs[:,a,b,0].T
        monitor=s.monitor.get()[a,b,0]
        assert np.max(abs(s.T.get()[:,a,b,:]))<1.e-12
        tensor=np.empty_like(g)
        tensor[:,I,J]=tensor[:,J,I]=gpu_acc
        row.update(gpu_accel=rms(gpu_acc),gpu_gauge=rms(monitor),
                   frame_gpu_accel=frame_rms(tensor),
                   compare_accel=float(abs(gpu_acc-acc).max()),
                   compare_gauge=float(abs(monitor-gauge).max()))
        assert row['compare_accel']<1.e-10 and row['compare_gauge']<1.e-11
    return row


def check(gpu=False):
    rows=[]
    for k in (1,2,4):
        row=residuals(BASE*k,gpu)
        print(row,flush=True)
        rows.append(row)
    keys=['ricci','gauge','accel','frame_ricci']
    if gpu:
        keys+=['gpu_accel','gpu_gauge','frame_gpu_accel']
    orders={}
    for key in keys:
        v=np.array([r[key] for r in rows])
        orders[key]=np.log2(v[:-1]/v[1:]).tolist()
    print('orders',orders)
    for key in keys:
        assert min(orders[key])>1.7,key
    return dict(model='stationary Schwarzschild in harmonic vacuum patch',mass=MASS,D=D,
                max_x=float(grid(BASE)[-1]),rows=rows,orders=orders)


def test_coulomb_ricci():
    check(True)


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cuda',action='store_true')
    cli.add_argument('--out',type=Path)
    args=cli.parse_args()
    results=check(args.cuda)
    if args.out:args.out.write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
