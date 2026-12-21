"""Incremental torsion of a finite portal. All lengths and times in h.
No divisions by the signed material inertia. Coordinates (u,y) with x=s/h=X(u).
Two vacuum ends, natural free faces, unforced, linear, axisymmetric odd sector.
Python 3, numpy, scipy. From workspace root run python tests/portal_incremental.py.
"""
from dataclasses import dataclass
import argparse
import numpy as np
from scipy import sparse as sp
from scipy.sparse.linalg import splu, eigsh

L=np.pi/2
D=2/(.18/np.pi)
star=np.arccos(L/2)
# Units for density and elastic moduli: C_G/h^2.
DENSITY=24.
MU=6.
LAME=3.
SOUND=.9


def mesh(n,fit):
    # Smooth, odd coordinate map. Choose a pair of nodes at the known W_phi zeros.
    assert n%2==0 and n>=12
    dx=2*L/n
    u=(np.arange(n+1)-n//2)*dx
    k=round(star/dx)
    e=(star-u[n//2+k])/np.sin(2*u[n//2+k]) if fit else 0.
    assert 2*abs(e)<.45
    def mapx(q):
        return q+e*np.sin(2*q),1+2*e*np.cos(2*q)
    return u,dx,k,mapx


def average(a,axis):
    z=np.moveaxis(a,axis,0)
    p=np.pad(z,[(1,1),(0,0)])
    return np.moveaxis(.5*(p[1:]+p[:-1]),0,axis)


def div_adj(f,g,dx):
    return -(np.diff(np.pad(f,((1,1),(0,0))),axis=0)+
             np.diff(np.pad(g,((0,0),(1,1))),axis=1))/dx


def curl(f,g,dx):
    return (np.diff(g,axis=0)-np.diff(f,axis=1))/dx


def grad(v,dx):
    return np.diff(v,axis=0)/dx,np.diff(v,axis=1)/dx


@dataclass
class Body:
    mass:object
    kx:np.ndarray
    ky:np.ndarray
    signed:np.ndarray
    x:np.ndarray
    y:np.ndarray
    vol:np.ndarray
    dx:float


def body(n,kappa=2.,k0=.8,fit=True,model='gradient',density=DENSITY,mu=MU):
    u,dx,k,mapx=mesh(n,fit)
    uc=(u[1:]+u[:-1])/2
    w=np.ones(n+1)
    w[[0,-1]]=.5
    # Composite Simpson for the potential. Its integral involves a near cancellation.
    q=np.ones(n+1)
    q[1::2]=4
    q[2:-1:2]=2
    q=q/3
    x,J=mapx(u[:,None])
    y=u[None,:]
    c,z=np.cos(x),np.cos(y)
    c[[0,-1]]=0.
    z[:,[0,-1]]=0.
    if fit:
        # Exact analytic values at both roots and at the boundaries, not a cutoff.
        assert abs(x[n//2+k,0]-star)<1.e-14
        c[[n//2-k,n//2+k]]=L/2
    b=L-c
    p=1+b*z/D
    vol=J*b*p**3*np.outer(w,w)
    V=2*c*z*(2*c-L)*J/(D*p**2)*np.outer(q,q)
    signed=V*p**4
    if fit:
        assert (signed[[n//2-k,n//2+k]]==0).all()
    # Natural zero flux at outer edges. Rotation-gradient coefficients vanish
    # in the outward normal direction on the material-vacuum interface.
    xc,jc=mapx(uc[:,None])
    cc=np.cos(xc)
    bc=L-cc
    px=1+bc*z/D
    zy=np.cos(uc[None,:])
    py=1+b*zy/D
    if model=='local':
        # Solid plus a separate zero-shear fluid. Conserved fluid angular momentum
        # is zero. Use the solid inertia, never the sum of both inertias.
        def rphi(cos_x,cos_y):
            width=L-cos_x
            return cos_x*cos_y*(2*cos_x-L)/(width*(D+width*cos_y))
        kin=2*(density+rphi(c,z))*vol
        kx=2*(mu+rphi(cc,z))*bc*px**3*w[None,:]/jc
        ky=2*(mu+rphi(c,zy))*J*py**3*w[:,None]/b
        assert min(np.min(kin),np.min(kx),np.min(ky))>0
        return Body(sp.diags(kin.ravel(),format='csc'),kx,ky,signed,x,y,vol,dx)
    if model!='gradient':
        raise ValueError(model)
    ax=cc*bc*w[None,:]/(jc*px)
    ay=zy*J*w[:,None]/(b*py)
    kx=k0*px**4*ax
    ky=k0*py**4*ay
    d=sp.diags([-np.ones(n),np.ones(n)],[0,1],shape=(n,n+1),format='csr')/dx
    I=sp.eye(n+1,format='csr')
    gx=sp.kron(d,I,format='csr')
    gy=sp.kron(I,d,format='csr')
    P=sp.diags(p.ravel()**2)
    cap=P@(gx.T@sp.diags(ax.ravel())@gx+gy.T@sp.diags(ay.ravel())@gy)@P
    mv=(sp.diags(signed.ravel())+kappa*cap).tocsc()
    return Body(mv,kx,ky,signed,x,y,vol,dx)


def spectrum(n,kappa=2.,fit=True):
    a=body(n,kappa,fit=fit)
    # Congruence by p^2 sends the constant vector to the exact null direction
    # of the derivative term. The continuum lower bound is proven separately.
    W=sp.diags(a.vol.ravel(),format='csc')
    ev=eigsh(a.mass,k=3,M=W,sigma=0.,which='LM',return_eigenvectors=False,
             v0=np.random.default_rng(9).normal(size=W.shape[0]))
    return np.sort(ev)


def initial_packet(x,y,location):
    # Compact support. For centre, the full initial support is between -star and star.
    if location=='core':
        s0,y0,radius=.15,-.06,.42
    elif location=='outer':
        s0,y0,radius=1.15,.03,.31
    elif location=='cross':
        s0,y0,radius=star,-.06,.5
    else:
        raise ValueError(location)
    return np.maximum(1-((x-s0)**2+(.75*y-y0)**2)/radius**2,0.)**5


def solve(n=48,duration=5,kappa=2.,k0=.8,fit=True,extra=1.,location='core',report=False,
          model='local',density=DENSITY,mu=MU,samples=1,trace=None):
    a=body(n,kappa,k0,fit,model,density,mu)
    u,dx,k,mapx=mesh(n,fit)
    if model=='local':
        inertia=a.mass.diagonal()
        def solve_mass(load):
            return load/inertia
    else:
        solve_mass=splu(a.mass).solve
    speed=np.zeros_like(a.vol)
    if trace is not None:
        trace['x']=a.x[:,0].copy()
        trace['v']=[]
    psi=initial_packet(a.x,a.y,location)
    qx,qy=grad(-psi,dx)
    # Width from the nearest matter boundary exceeds the total possible light path.
    pad=int(np.ceil((duration+extra)/dx))
    assert pad*dx<D
    stop=pad+n
    N=stop+pad
    coords=(np.arange(N)+.5-N/2)*dx
    x,J=mapx(coords[:,None])
    y=coords[None,:]
    b=np.where(abs(x)<L,L-np.cos(x),abs(x))
    B=np.where(abs(y)<L,b,1.)
    r=1+np.where(abs(y)<L,b*np.cos(y),L-abs(y))/D
    wx=r**3*B/J
    wy=r**3*J/B
    wb=r**3/(J*B)
    exw=average(wx,1)
    eyw=average(wy,0)
    X=np.s_[pad:stop,pad:stop+1]
    Y=np.s_[pad:stop+1,pad:stop]
    nodes=np.s_[pad:stop+1,pad:stop+1]
    region=np.s_[pad:stop,pad:stop]
    ex=np.zeros_like(exw)
    ey=np.zeros_like(eyw)
    mag=np.zeros_like(wb)
    sub=int(np.ceil(np.hypot(1/(.32*dx*J.min()),np.sqrt(2*mu))))
    if trace is not None:
        trace['tau']=np.arange(duration*sub+1)/sub
    dt=1/sub
    assert 0<samples<=sub
    output_steps=set(np.rint(np.arange(duration*samples+1)*sub/samples).astype(int))
    if report:
        print('n',n,'root-node',fit,'seed',location,'model',model,'steps/unit',sub)
        print('tau  T_m    V_m    G     endA  endB   ext_strain   v_at_zero  disc_err   Gauss   curl    edge')
    table=[]
    for step in range(duration*sub+1):
        output=step in output_steps
        if trace is not None:
            previous=speed[:,n//2].copy()
        if output:
            e0,f0,v0=ex.copy(),ey.copy(),speed.copy()
        H=wb*mag
        kick=dt if step else dt*.5
        ex-=kick/dx*np.diff(np.pad(H,((0,0),(1,1))),axis=1)/exw
        ey+=kick/dx*np.diff(np.pad(H,((1,1),(0,0))),axis=0)/eyw
        sx=a.kx*qx
        sy=a.ky*qy
        ex[X]-=kick*sx/exw[X]
        ey[Y]-=kick*sy/eyw[Y]
        accel=solve_mass(div_adj(sx,sy,dx).ravel()).reshape(speed.shape)
        speed+=kick*accel
        if trace is not None:
            trace['v'].append(.5*(previous+speed[:,n//2]) if step else previous)
            if step==0:
                trace['accel']=accel.copy()
        if output:
            if not step:
                e0,f0,v0=-ex,-ey,-speed
            e,f,v=(ex+e0)*.5,(ey+f0)*.5,(speed+v0)*.5
            Mv=(a.mass@speed.ravel()).reshape(speed.shape)
            Msync=(a.mass@v.ravel()).reshape(v.shape)
            potential=np.sum(sx*qx)+np.sum(sy*qy)
            ct=np.sum(wb*mag**2)+np.sum(exw*ex*e0)+np.sum(eyw*ey*f0)
            disc=ct+potential+np.sum(Mv*v0)
            if not step:
                start=disc
                scale=potential
                assert scale>0
            # Common factor dx^2/2 cancels in all energy fractions.
            g=(wb*mag**2+.5*wx*(e[:,1:]**2+e[:,:-1]**2)+.5*wy*(f[1:]**2+f[:-1]**2))
            gauss=div_adj(exw*ex,eyw*ey,dx)
            gauss[nodes]+=Mv
            # At fitted roots, use half the contribution touching each interface node.
            # Count edge midpoints on either side instead of assigning an edge twice.
            xx=a.x[:,0]
            mid=(xx[1:]+xx[:-1])/2
            atroot=np.isclose(abs(xx),star,rtol=0.,atol=2e-14)
            outside=(np.sum((sx*qx)[abs(mid)>star])+
                     np.sum((sy*qy)[(abs(xx)>star)&(~atroot)])+
                     .5*np.sum((sy*qy)[atroot]))
            rootval=np.interp(star,xx,v[:,n//2])
            edge=g[[0,-1],:].sum()+g[:,[0,-1]].sum()
            row=np.array([step/sub,np.sum(Msync*v)/scale,potential/scale,np.sum(g)/scale,
                          np.sum(g[:pad])/scale,np.sum(g[stop:])/scale,outside/scale,rootval,
                          (disc-start)/scale,np.max(np.abs(gauss)),
                          np.max(np.abs(curl(qx,qy,dx)-mag[region])),edge/scale])
            table.append(row)
            if report:
                print(" ".join(f"{val:.7g}" for val in row),flush=True)
        if step==duration*sub:
            break
        mag+=dt*curl(ex,ey,dx)
        vx,vy=grad(speed,dx)
        qx+=dt*(ex[X]-vx)
        qy+=dt*(ey[Y]-vy)
    table=np.array(table)
    assert np.isfinite(table).all()
    assert np.min(table[:,1:7])>=-1.e-10
    assert np.max(abs(table[:,8]))<1.e-8
    assert np.max(abs(table[:,9:11]))<1.e-7
    assert np.max(table[:,-1])<1.e-9
    return table


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument('--n',type=int,nargs='+',default=[24,48,96])
    ap.add_argument('--duration',type=int,default=5)
    ap.add_argument('--kappa',type=float,default=2.)
    ap.add_argument('--k0',type=float,default=.8)
    ap.add_argument('--unfitted',action='store_true')
    ap.add_argument('--extra',type=float,default=1.)
    ap.add_argument('--model',choices=['local','gradient'],default='local')
    ap.add_argument('--location',choices=['core','outer','cross'],default='core')
    args=ap.parse_args()
    for n in args.n:
        if args.model=='gradient':
            print('generalized mass eigenvalues near zero',spectrum(n,args.kappa,not args.unfitted))
        solve(n,args.duration,args.kappa,args.k0,not args.unfitted,args.extra,args.location,True,args.model)
