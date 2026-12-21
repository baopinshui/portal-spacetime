"""Small, independent CPU Einstein residual checks for the CUDA feedback."""
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from .constraint_force import ConstraintForce, _bounds, _table, device_bytes, cp
    from .test_momentum_symbol import _case
    from .projection_residual import collar
else:
    from constraint_force import ConstraintForce, _bounds, _table, device_bytes, cp
    from test_momentum_symbol import _case
    from projection_residual import collar


def _input():
    q,u,gamma,beta,alpha=_case()
    nx,ny,nz=q.shape
    q.c=SimpleNamespace(nz=nz)
    q.header=''.join(f'#define {k} ({v})\n' for k,v in dict(
        NX=nx,NY=ny,Z=nz,GN=nx*ny*nz,DZ=q.dz).items())
    t=np.random.default_rng(101).normal(size=(10,*q.shape))
    (i,j,_),(k,l,_)=_bounds(q)
    G=np.linalg.inv(gamma)
    V=np.gradient(q.x)[:,None,None]*np.gradient(q.y)[None,:,None]*q.dz*np.sqrt(np.linalg.det(gamma))
    V[:i]=0.
    V[j:]=0.
    V[:,:k]=0.
    V[:,l:]=0.
    return q,u,t,alpha,beta,G,V


def _norm(r,alpha,beta,G,V):
    ri=np.moveaxis(r[1:],0,-1)
    H=r[0]-(ri*beta).sum(-1)
    S=ri*alpha[...,None]
    return (V*H**2).sum(),(V*np.einsum('...i,...ij,...j->...',S,G,S)).sum()


def _gauge_lift(w,alpha,beta,G):
    a,b=np.triu_indices(3)
    W=np.empty((*alpha.shape,3,3))
    W[...,a,b]=W[...,b,a]=np.moveaxis(w,0,-1)
    shift=np.einsum('...ij,...j->...i',W,beta)
    lapse=(shift*beta).sum(-1)-alpha**2*(W*G).sum((-1,-2))
    return np.concatenate([lapse[None],np.moveaxis(shift,-1,0),w])


def test_cpu_quadratic_and_gauge():
    # Fixed metric: momentum is affine and H has an exact quadratic term.
    q,u,t,alpha,beta,G,V=_input()
    assert np.min(u[0])<1.<np.max(u[0])
    w=np.random.default_rng(44).normal(size=u[14:].shape)
    v=np.zeros_like(u)
    v[10:]=_gauge_lift(w,alpha,beta,G)
    r,c=collar(u,t,q.info)
    plus,cp1=collar(u+v,t,q.info)
    minus,cm1=collar(u-v,t,q.info)
    np.testing.assert_allclose(cp1,c,atol=1.e-13)
    np.testing.assert_allclose(cm1,c,atol=1.e-13)
    even=.5*(plus+minus)-r
    np.testing.assert_allclose(even[1:],0.,atol=2.e-13)
    W=np.moveaxis(w,0,-1)[...,[ [0,1,2], [1,3,4], [2,4,5] ]]
    L=G@W
    quad=((L*L.swapaxes(-1,-2)).sum((-1,-2))-np.trace(L,axis1=-1,axis2=-2)**2)/(8*alpha**2)
    np.testing.assert_allclose(even[0][V>0],quad[V>0],atol=2.e-13)


def _device(q,u,t):
    try:available=cp.cuda.runtime.getDeviceCount()
    except cp.cuda.runtime.CUDARuntimeError:available=0
    if not available:pytest.skip('CUDA validation requires a device')
    return SimpleNamespace(mesh=q,U=cp.asarray(u),T=cp.asarray(t),Gacc=cp.zeros(u.shape),
                           fail=cp.zeros(43,cp.int32))


def test_subcycle_preserves_exterior_endpoint_buffer():
    if __package__:from .subcycle import distance
    else:from subcycle import distance
    q=SimpleNamespace(graded=True,info=dict(clock=dict(step=1),guard=(2,3)),ox=21,oy=23,
                      nx=85,ny=91,x=np.linspace(-3.,3.,85),y=np.linspace(-3.,3.,91))
    (i,j,_),(k,l,_)=_bounds(q)
    assert np.max(distance(q)[i+1:j-1,k+1:l-1])<-2
    assert max(np.max(abs(q.x[i+1:j-1])),np.max(abs(q.y[k+1:l-1])))<2.5


def test_feedback_against_cpu():
    q,u,t,alpha,beta,G,V=_input()
    s=_device(q,u,t)
    f=ConstraintForce(s,.45)
    assert sum(a.nbytes for a in (f.res,f.force,f.table,f.stats))==device_bytes(q)
    with pytest.raises(RuntimeError):f.apply(s,.01)
    d=f.measure(s)
    r,c=collar(u,t,q.info)
    H2,M2=_norm(r,alpha,beta,G,V)
    t0=(-t[:4]+np.einsum('...j,ij...->i...',beta,t[np.array([[1,2,3],[4,5,6],[5,7,8],[6,8,9]])]))/alpha**2
    source=sum(_norm(t0,alpha,beta,G,V))
    np.testing.assert_allclose([d['force_H']**2,d['force_M']**2,d['force_source']**2,
                                d['force_ratio']**2],[H2,M2,source,(H2+M2)/source],rtol=5.e-14)
    assert d['force_bound']>0. and d['force_power']>0.
    dt=.6/d['force_bound']
    f.apply(s,dt)
    a=s.Gacc.get()
    np.testing.assert_array_equal(s.U.get(),u)
    np.testing.assert_array_equal(s.T.get(),t)
    np.testing.assert_array_equal(a[:10],0.)
    np.testing.assert_allclose(a[10:],_gauge_lift(a[14:],alpha,beta,G),atol=3.e-14)
    (i,j,_),(k,l,_)=_bounds(q)
    mask=np.ones(q.shape,dtype=bool)
    mask[i+1:j-1,k+1:l-1]=False
    np.testing.assert_array_equal(a[:,mask],0.)
    def objective(h):
        rr,cc=collar(u+h*a,t,q.info)
        np.testing.assert_allclose(cc,c,atol=2.e-13)
        return .5*sum(_norm(rr,alpha,beta,G,V))
    assert objective(1.)<.5*(H2+M2)
    # This four-point stencil differentiates the quartic objective exactly.
    deriv=(objective(-2.)-8.*objective(-1.)+8.*objective(1.)-objective(2.))/(12.*dt)
    np.testing.assert_allclose(deriv,-d['force_power'],rtol=1.e-11)
    s.Gacc.fill(0.)
    assert f.measure(s,report=False)=={}
    f.apply(s,dt)
    np.testing.assert_array_equal(a,s.Gacc.get())
    assert not s.fail.get()[0]
    t[0,i+1,k+1,0]=np.nan
    s.T.set(t)
    f.measure(s,report=False)
    assert s.fail.get()[0]==9


def test_zero_feedback_at_equilibrium():
    q,u,t,*_=_input()
    u.fill(0.)
    t.fill(0.)
    X,Y=np.cos(q.x[:,None]),np.cos(q.y[None,:])
    b=np.pi/2-X
    i,j=X/b,X*Y/(q.D+b*Y)
    t[0]=-np.where((X>=0.)&(Y>=0.),i+j-i*j,0.)[...,None]
    s=_device(q,u,t)
    f=ConstraintForce(s,.4)
    d=f.measure(s)
    f.apply(s,.1)
    assert d['force_ratio']<1.e-13
    np.testing.assert_allclose(s.Gacc.get(),0.,atol=1.e-14)


def test_covariant_normalization_against_six_cpu_columns():
    """Independent tensor columns, including the periodic seam and the taper."""
    q,u,t,alpha,beta,G,V=_input()
    s=_device(q,u,t)
    f=ConstraintForce(s,.45)
    f.measure(s)
    f.apply(s,1.)
    acc=s.Gacc.get()
    tab=_table(q)
    a,b=np.triu_indices(3)
    pair=np.array([[0,1,2],[1,3,4],[2,4,5]])
    r=collar(u,t,q.info)[0]
    def dot(r,z):
        ri=np.moveaxis(r[1:],0,-1)
        zi=np.moveaxis(z[1:],0,-1)
        H=r[0]-(ri*beta).sum(-1)
        K=z[0]-(zi*beta).sum(-1)
        return (V*(H*K+alpha**2*np.einsum('...i,...ij,...j->...',ri,G,zi))).sum()
    (x0,x1,_),(y0,y1,_)=_bounds(q)
    for x,y,z in [(x0+1,y0+1,0),(6,6,6),(7,8,2),(x1-2,y1-2,0)]:
        p=x,y,z
        P=np.linalg.cholesky(np.linalg.inv(G[p]))
        deriv=[]
        trace=0.
        for i,j in zip(a,b):
            w=np.zeros((3,3))
            w[i,j]=w[j,i]=1.
            v=np.zeros_like(u)
            v[14:,x,y,z]=(P@w@P.T)[a,b]
            # H is quadratic, S affine. Centered differencing is exact.
            delta=(collar(u+v,t,q.info)[0]-collar(u-v,t,q.info)[0])*.5
            mass=4*alpha[p]**2/(V[p]*(1.+(i!=j)))
            trace+=mass*dot(delta,delta)
            deriv.append(-mass*dot(r,delta))
        row=(x-x0)*(y1-y0)+y-y0
        d=G[p][0,0]*tab[72,row]+G[p][1,1]*tab[73,row]+G[p][2,2]/q.dz**2
        scale=.45*tab[71,row]*alpha[p]*np.sqrt(d)/max(d,trace)
        expected=scale*P@np.array(deriv)[pair]@P.T
        np.testing.assert_allclose(acc[14:,x,y,z][pair],expected,rtol=2.e-12,atol=2.e-13)


def test_rotated_collapsing_axis():
    """A longitudinal violation drives the transverse trace only, even for
    a very short, rotated axis. A constraint-satisfying TT wave stays free."""
    n,nz=17,12
    q=SimpleNamespace(c=SimpleNamespace(nz=nz),shape=(n,n,nz),D=12.,dz=.375,
                      x=np.linspace(-3.,3.,n),y=np.linspace(-3.,3.,n))
    q.header=''.join(f'#define {k} ({v})\n' for k,v in dict(
        NX=n,NY=n,Z=nz,GN=n*n*nz,DZ=q.dz).items())
    u=np.zeros((20,*q.shape))
    t=np.zeros((10,*q.shape))
    s=_device(q,u,t)
    tab=_table(q)
    tab[:62]=0.  # Flat reference with spatial block set below.
    R,_=np.linalg.qr(np.random.default_rng(4317).normal(size=(3,3)))
    a,b=np.triu_indices(3)
    pair=np.array([[0,1,2],[1,3,4],[2,4,5]])
    wave=np.sin(np.arange(nz)*2.*np.pi/nz)
    f=ConstraintForce(s,.45)
    for lam in (1.,1.57e-4,1.e-6):
        gam=R@np.diag([lam,1.,17.225])@R.T
        P=np.linalg.cholesky(gam)
        E=np.linalg.inv(P)
        k=E[:,2]/np.linalg.norm(E[:,2])
        tab[4:10]=gam[a,b,None]
        f.table.set(tab)
        u.fill(0.)
        t.fill(0.)
        t[1:4]=(P@k)[:,None,None,None]*wave
        s.U.set(u)
        s.T.set(t)
        s.Gacc.fill(0.)
        f.measure(s)
        f.apply(s,1.)
        w=s.Gacc.get()[14:,n//2,n//2,0][pair]
        W=E@w@E.T
        assert .1<np.linalg.norm(W)<.2
        assert np.linalg.norm(W@k)<2.e-9
        assert abs(R[:,0]@w@R[:,0])<.2*lam

        # A TT perturbation at fixed spatial metric needs the quadratic
        # Hamiltonian term in the energy density to be exactly constrained.
        pol=np.cross(k,[.2,.3,.7])
        pol/=np.linalg.norm(pol)
        pol2=np.cross(k,pol)
        tt=np.outer(pol,pol)-np.outer(pol2,pol2)
        u[14:]=(P@tt@P.T)[a,b,None,None,None]*wave
        t.fill(0.)
        t[0]=-.125*np.sum(tt**2)*wave**2
        s.U.set(u)
        s.T.set(t)
        s.Gacc.fill(0.)
        f.measure(s)
        f.apply(s,1.)
        wt=np.moveaxis(s.Gacc.get()[14:],0,-1)[...,pair]
        leak=np.max(np.linalg.norm(E@wt@E.T,axis=(-1,-2)))
        assert leak<5.e-8
        assert not s.fail.get()[0]
