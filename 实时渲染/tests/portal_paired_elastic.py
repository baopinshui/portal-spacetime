"""Checks for the signed elastic pair. Units h=c=C_G=1.
No unweighted inertia division at an edge and no perturbation of the static metric.
The final regression evolves the *linear* axial sector only.
"""
import numpy as np
from portal_incremental import L,D,star,mesh,grad,div_adj,curl,average,initial_packet

d=12.
mu=d/4
signs=np.array([1.,-1.])
I=np.eye(3)


def weight(c,z):
    X,Y=c,L*z
    r=np.hypot(X,Y)
    H=r+8*np.divide(X*Y,r,out=np.zeros_like(r),where=r!=0)
    # Continuous value H=0 at the material corner.
    return H/(1+H-X)


def law(c,z):
    b=L-c
    r=D+b*z
    a=c/b
    t=c*z/r
    W=np.stack(np.broadcast_arrays(-a-t,-a+a*t,-t+a*t),axis=-1)
    return W,weight(c,z)


def impulse(W,w,j):
    """Rank-one K. Split normal derivatives to cancel the exact energy increments.
    j is a physical momentum in the static frame, well inside the material.
    Fixed-point substitutions evaluate the local analytic branch at small data.
    """
    assert np.all(w>0)
    D0=d*w[None,:,None]
    A=signs[:,None,None]*W[None,:,:]/2
    s=np.zeros_like(A[:,:,:1])
    for _ in range(5):
        r=np.sqrt(1-s)
        R=D0*(1/(r*(1+r))-3*s/16)+A/2
        M=D0*(1/r-s/4)+A
        b=j/(M/np.sqrt(R)).sum(axis=0)
        v=-signs[:,None,None]*b/np.sqrt(R)
        s=np.sum(v*v,axis=-1,keepdims=True)
    assert s.max()<.01
    return v


def check_data():
    rng=np.random.default_rng(51)
    x,y,t=rng.uniform(-1,1,(3,10000))
    x[:400]=np.tile([star,-star],200)
    c,z=np.cos(x),np.cos(y)
    b=L-c
    r=D+b*z
    t=t*np.pi
    W,w=law(c,z)
    V=signs[:,None,None,None]
    # Smooth data may be cut off away from the support. Test a cross-section
    # and nontrivial azimuthal phase, including both zero lines.
    f=np.maximum(1-x*x-y*y,0.)
    a=.05*(1+.3*np.cos(3*t)+.2*np.sin(5*t))
    da=.05*(-.9*np.sin(3*t)+np.cos(5*t))
    kap=a*f**8
    j=np.stack((kap*np.sin(x)*(1/b+z/r),16*y*a*f**7/b,-da*f**8/r),axis=-1)
    v=impulse(W,w,j)
    def stress(v):
        B=I-v[...,None]*v[...,None,:]
        n=np.sqrt(np.linalg.det(B))
        Wmat=I*W[:,None,:]
        U=(Wmat*B).sum(axis=(-1,-2))/4+V[...,0,0]*w*(d*n+mu/4*((B-I)**2).sum(axis=(-1,-2)))
        M=Wmat/2+V*w[:,None,None]*(d*n[:,:,None,None]*np.linalg.inv(B)+mu*(B-I))
        Mv=(M@v[...,None])[...,0]
        E=U+(Mv*v).sum(axis=-1)
        S=M-U[...,None,None]*I
        return E.sum(axis=0),-Mv.sum(axis=0),S.sum(axis=0)
    E0,j0,S0=stress(v*0)
    E,P,S=stress(v)
    rho=.5*W.sum(axis=-1)
    np.testing.assert_allclose(S0,(W-rho[:,None])[:,None,:]*I,atol=1e-13)
    assert np.max(abs(E0-rho))<1.e-13 and not j0.any()
    print('rank-one K: max |v|, Hamiltonian, momentum, change of spatial stress',
          np.linalg.norm(v,axis=2).max(),2*np.max(abs(E-rho)),np.max(abs(j-P)),np.max(abs(S-S0)))
    assert 2*np.max(abs(E-rho))<1.e-13 and np.max(abs(j-P))<1.e-13
    # Deformed acoustic tensors in each rest frame: eigenvalues(B) in [0.8,1.2].
    for sig in signs:
        F=rng.normal(size=(len(w),3,3))
        O=np.linalg.qr(F)[0]
        eig=rng.uniform(.8,1.2,size=(len(w),3))
        B=(O*eig[:,None,:])@O.transpose(0,2,1)
        l=rng.normal(size=(len(w),3))
        l/=np.linalg.norm(l,axis=-1)[:,None]
        Z=(O@(l*np.sqrt(eig))[:,:,None])
        common=I*(sig*W/(2*w[:,None]))[:,None,:]+mu*(B-I)
        M=common+d*np.sqrt(np.linalg.det(B))[:,None,None]*np.linalg.inv(B)
        A=common+mu*((Z**2).sum(axis=1)[:,:,None]*I+Z@Z.transpose(0,2,1))
        assert np.linalg.eigvalsh(A).min()>.909
        assert np.linalg.eigvalsh(M-A).min()>1.56


def phase_coeff(n,mapx,u,dx):
    # Control volumes, including the four corners, use quarter cells.
    def raw(X,Y):
        x,J=mapx(X)
        c,z=np.cos(x),np.cos(Y)
        W,w=law(c,z)
        b=L-c
        p=1+b*z/D
        return b,J,p,w,W[...,2]/2
    def values(X,Y,kind):
        b,J,p,w,W=raw(X,Y)
        geom=2*p**3*[J*b,b/J,J/b][kind]
        return geom*((mu if kind else d)*w+signs[:,None,None]*W)
    def dual(i):
        return u[:-1]+dx*(.25 if i==0 else .75)
    M=np.zeros((2,n+1,n+1))
    Kx=np.zeros((2,n,n+1))
    Ky=np.zeros((2,n+1,n))
    mid=(u[1:]+u[:-1])/2
    for i in range(2):
        s=slice(i,i+n)
        Kx[:,:,s]+=.5*values(mid[:,None],dual(i)[None,:],1)
        Ky[:,s,:]+=.5*values(dual(i)[:,None],mid[None,:],2)
        for j in range(2):
            M[:,s,j:j+n]+=.25*values(dual(i)[:,None],dual(j)[None,:],0)
    assert min(Kx.min(),Ky.min(),M.min())>0.
    return M,Kx,Ky

def check_torsion(n,fit=True,duration=3,extra=1.):
    u,dx,k,mapx=mesh(n,fit)
    M,Kx,Ky=phase_coeff(n,mapx,u,dx)
    psi=initial_packet(mapx(u[:,None])[0],u[None,:],'cross')
    qx,qy=[np.stack((q,q)) for q in grad(-psi,dx)]
    v=np.zeros_like(M)
    pad=int(np.ceil((duration+extra)/dx))
    assert pad*dx<D
    stop=pad+n
    N=stop+pad
    a=(np.arange(N)+.5-N/2)*dx
    x,J=mapx(a[:,None])
    y=a[None,:]
    b=np.where(abs(x)<L,L-np.cos(x),abs(x))
    B=np.where(abs(y)<L,b,1.)
    p=1+np.where(abs(y)<L,b*np.cos(y),L-abs(y))/D
    wb=p**3/(J*B)
    wx=average(p**3*B/J,1)
    wy=average(p**3*J/B,0)
    X=np.s_[pad:stop,pad:stop+1]
    Y=np.s_[pad:stop+1,pad:stop]
    nodes=np.s_[pad:stop+1,pad:stop+1]
    ex=np.zeros_like(wx)
    ey=np.zeros_like(wy)
    mag=np.zeros_like(wb)
    sub=int(np.ceil(1/(.26*dx*J.min())))
    dt=1/sub
    drift=0.
    for step in range(duration*sub+1):
        save=step%sub==0
        if save:
            e0,f0,v0=ex.copy(),ey.copy(),v.copy()
        H=wb*mag
        kick=dt if step else dt*.5
        ex-=kick/dx*np.diff(np.pad(H,((0,0),(1,1))),axis=1)/wx
        ey+=kick/dx*np.diff(np.pad(H,((1,1),(0,0))),axis=0)/wy
        sx=Kx*qx
        sy=Ky*qy
        ex[X]-=kick*(sx[0]-sx[1])/wx[X]
        ey[Y]-=kick*(sy[0]-sy[1])/wy[Y]
        for i in range(2):
            v[i]+=kick*div_adj(sx[i],sy[i],dx)/M[i]
        if save:
            if not step:
                e0,f0,v0=-ex,-ey,-v
            W=(sx*qx).sum(axis=(1,2))+(sy*qy).sum(axis=(1,2))
            disc=np.sum(wb*mag**2)+np.sum(wx*ex*e0)+np.sum(wy*ey*f0)+signs@(W+(M*v*v0).sum(axis=(1,2)))
            if not step:
                scale=W.sum()
                start=disc
            drift=max(drift,abs(disc-start)/scale)
            gauss=div_adj(wx*ex,wy*ey,dx)
            gauss[nodes]+=M[0]*v[0]-M[1]*v[1]
            assert np.max(abs(gauss))<1.e-8 and drift<2.e-12
            assert np.max(abs(mag[[0,-1],:]))<1.e-8 and np.max(abs(mag[:,[0,-1]]))<1.e-8
            G=(np.sum(wb*mag**2)+np.sum(wx*(ex+e0)**2)/4+np.sum(wy*(ey+f0)**2)/4)/scale
            solid=(W+(M*(v+v0)**2).sum(axis=(1,2))/4)/scale
        if step==duration*sub: break
        mag+=dt*curl(ex,ey,dx)
        for i in range(2):
            vx,vy=grad(v[i],dx)
            qx[i]+=dt*(ex[X]-vx)
            qy[i]+=dt*(ey[Y]-vy)
    print('n, fit, tau, G, abs E+, abs E-, invariant drift, max Gauss:',
          n,fit,duration,G,*solid,drift,abs(gauss).max(),flush=True)
    return np.array((G,*solid))


if __name__=='__main__':
    check_data()
    a=check_torsion(48)
    np.testing.assert_allclose(check_torsion(48,extra=2.),a,atol=1.e-12,rtol=1.e-10)
    for n in (96,144,192):
        check_torsion(n)
    check_torsion(96,False)
