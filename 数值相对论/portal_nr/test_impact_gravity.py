"""GPU RHS checks against a direct NumPy Ricci and derivative of Gamma."""
import numpy as np
import pytest

if __package__:
    from .impact_gravity import rhs
else:
    from impact_gravity import rhs


ETA=np.diag([-1.,1.,1.,1.])
SHAPE=(6,7,5,4,4)
INTERIOR=np.s_[1:-1,1:-1,1:-1]


def _random(seed):
    rng=np.random.default_rng(seed)
    def sym():
        x=rng.normal(size=SHAPE)
        return .004*(x+x.swapaxes(-2,-1))
    return ETA+sym(),sym(),sym()


def _interior(a):
    return a[INTERIOR].reshape(-1,4,4)


def _jet(m,v,t,tt,h):
    """Differentiate connection explicitly, without Riemann pair reduction."""
    g=_interior(m)
    n=len(g)
    d=np.zeros((n,4,4,4))
    q=np.zeros((n,4,4,4,4))
    d[:,0]=_interior(v)
    for i in range(3):
        p,b=np.roll(m,-1,i),np.roll(m,1,i)
        d[:,i+1]=_interior(p-b)/(2*h)
        q[:,i+1,i+1]=_interior(p-2*m+b)/h**2
        q[:,i+1,0]=q[:,0,i+1]=_interior(np.roll(v,-1,i)-np.roll(v,1,i))/(2*h)
        for j in range(i):
            mix=np.roll(p-b,-1,j)-np.roll(p-b,1,j)
            q[:,i+1,j+1]=q[:,j+1,i+1]=_interior(mix)/(4*h*h)
    q[:,0,0]=-tt*q[:,3,0] if np.ndim(tt)==0 else _interior(tt)
    u=np.linalg.inv(g)
    du=-u[:,None]@d@u[:,None]
    def lower(x):
        return .5*(x.swapaxes(-2,-3)+np.moveaxis(x,-3,-1)-x)
    L=lower(d)
    A=np.einsum('nab,nbij->naij',u,L)
    dA=np.einsum('ndab,nbij->ndaij',du,L)+np.einsum('nab,ndbij->ndaij',u,lower(q))
    R=(np.einsum('nkkij->nij',dA)-np.einsum('njkik->nij',dA)
       +np.einsum('nkkl,nlij->nij',A,A)-np.einsum('nkjl,nlik->nij',A,A))
    T=_interior(t)
    trace=lambda x:np.einsum('nij,nij->n',u,x)[:,None,None]
    constraint=(u@(R-T-.5*g*trace(R)))[:,0,:]
    residual=R-T+.5*g*trace(T)
    return g,u,du,A,dA,residual,constraint,q[:,0,0]


@pytest.mark.parametrize('damping',[0.,2.3])
def test_nonlinear_gh_against_direct_ricci(damping):
    h=.067
    a=(*_random(19),.5)
    b=(*_random(31),_random(32)[1])
    m,v,t=_random(57)
    acc,diag=rhs(m,v,t,h,a,b,damping)
    # Compute the live acceleration using a *different* trial g_tt = 0.
    g,u,du,A,dA,R,raw,_=_jet(m,v,t,np.zeros_like(m),h)
    defect=raw.copy()
    subtract=np.zeros_like(g)
    diff=A.copy()
    for ref in (a,b):
        _,ur,_,Ar,dAr,Rr,cr,q=_jet(*ref,h)
        subtract+=q+2*Rr/ur[:,0,0,None,None]
        diff-=Ar
        dA-=dAr
        defect-=cr
    C=np.einsum('nij,nkij->nk',u,diff)
    dC=np.einsum('npij,nkij->npk',du,diff)+np.einsum('nij,npkij->npk',u,dA)
    nabla=dC+np.einsum('nkpl,nl->npk',A,C)
    cov=nabla@g
    lower=np.einsum('nij,nj->ni',g,C)
    normal=np.zeros_like(C)
    normal[:,0]=-1/np.sqrt(-u[:,0,0])
    x=normal[:,:,None]*lower[:,None,:]
    drag=x+x.swapaxes(1,2)-g*np.sum(normal*C,axis=1)[:,None,None]
    expected=(2*R-cov-cov.swapaxes(1,2)+damping*drag)/u[:,0,0,None,None]-subtract
    np.testing.assert_allclose(_interior(acc),expected,rtol=1.e-12,atol=2.e-13)
    assert diag['gauge_max']==pytest.approx(np.linalg.norm(lower,axis=1).max(),rel=2.e-13)
    assert diag['constraint_raw_max']==pytest.approx(abs(raw).max(),rel=2.e-13)
    assert diag['constraint_max']==pytest.approx(abs(defect).max(),rel=2.e-13)


def test_isolated_references_cancel_and_overlap_survives():
    a=(*_random(1),.5)
    b=(*_random(2),-.5)
    z=np.zeros(SHAPE)
    flat=(ETA+z,z,z,0.)
    for ref,first,second in ((a,a,flat),(b,flat,b),(b,None,b)):
        acc,d=rhs(*ref[:3],.05,first,second)
        assert not acc.any()
        assert d['gauge_max']==d['constraint_max']==0.
        assert d['constraint_raw_max']>0.
    acc,d=rhs(a[0]+(b[0]-ETA),a[1]+b[1],a[2]+b[2],.05,a,b)
    assert abs(acc).max()>.001
    assert d['constraint_max']>.001
    np.testing.assert_array_equal(acc,acc.swapaxes(-2,-1))
    acc[INTERIOR]=0.
    assert not acc.any()


def test_flat_trace_reversal_and_invalid_slice():
    z=np.zeros(SHAPE)
    g=ETA+z
    t=z.copy()
    t[...,0,0]=.125
    acc,d=rhs(g,z,t,.1)
    np.testing.assert_array_equal(_interior(acc),np.broadcast_to(.125*np.eye(4),_interior(g).shape))
    assert d['constraint_max']==d['constraint_raw_max']==.125
    assert d['speed_max']==pytest.approx(np.sqrt(3.))
    g[2,2,2,0,0]=1.
    with pytest.raises(FloatingPointError):
        rhs(g,z,t,.1)


def test_compact_rims_subcell_gap_and_overlap():
    if __package__:
        from .common_space import Pair
        from .impact_geometry import cold
    else:
        from common_space import Pair
        from impact_geometry import cold
    p=Pair()
    h=.01
    xyz=np.moveaxis(np.indices((13,13,9)),0,-1)*h+[-6*h,np.sqrt(3.)-6*h,-4*h]
    for t in (-.002,0.,.005):
        def branch(s):
            m,d,T=cold(p,t,xyz,s)
            return m,d[...,0,:,:],T,-s*p.v
        a,b=branch(-1),branch(1)
        m=a[0]+(b[0]-ETA)
        v=a[1]+b[1]
        T=a[2]+b[2]
        acc,d=rhs(m,v,T,h,a,b,compact=True)
        if t<=0.:
            assert not acc.any()
            assert d['gauge_max']==d['constraint_max']==0.
            # A live wave on the vacuum part of the same stencil must survive.
            v[6,6,4,1,2]=v[6,6,4,2,1]=1.e-8
            perturbed,_=rhs(m,v,T,h,a,b,compact=True)
            assert abs(perturbed).max()>0.
        else:
            assert abs(acc).max()>1.e-7 and d['constraint_max']>0.


def test_quadratic_vacuum_plane_wave_converges():
    # Exact Brinkmann vacuum wave with harmonic transverse profile.
    k=np.array([1.,0.,0.,-1.])
    errors=[]
    for n in (8,16,32):
        h=.4/n
        x,y,z=np.meshgrid(*[(np.arange(n+3)-(n//2+1))*h]*3,indexing='ij')
        phase=8*(.013-z)
        wave=(x*x-y*y)[...,None,None]*np.outer(k,k)
        u=np.cos(phase)[...,None,None]*wave
        gt=-8*np.sin(phase)[...,None,None]*wave
        acc,d=rhs(ETA+u,gt,np.zeros_like(gt),h)
        errors.append([abs(_interior(acc+64*u)).max(),d['gauge_max'],d['constraint_raw_max']])
    ratios=np.array(errors[:-1])/np.array(errors[1:])
    assert np.all((ratios>3.9)&(ratios<4.1))
