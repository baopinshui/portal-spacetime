"""Whole-rim contact maps on all four faces and the periodic edges."""
import numpy as np
import pytest
from numpy.testing import assert_allclose
if __package__:
    from . import impact_stationary_surface_map as surface,impact_stationary_flow as flow
    from . import impact_bridge_exterior as ex,impact_bridge_slicing as sl
else:
    import impact_stationary_surface_map as surface,impact_stationary_flow as flow
    import impact_bridge_exterior as ex,impact_bridge_slicing as sl


@pytest.fixture(scope='module')
def grid():
    clock=sl.Slicing(sl.at.Atlas(core=.07875,shoulder=.09075),.732,1.55,.25,True)
    return ex.bg.Collar(ex.bg.bridge.Rim(slicing=clock),n=10,nz=48,guard=3,s=0.)


def boundary(grid):
    n=grid.n
    t=(np.arange(n)-.5*n)*grid.dx
    a=np.full(n,grid.rim.pair.a)
    edges=np.column_stack((np.r_[t,a,-t,-a],np.r_[-a,t,a,-t]))
    x=np.empty((4*n,grid.nz,3))
    x[:,:,:2]=edges[:,None]
    x[:,:,2]=grid.dx*np.arange(grid.nz)
    return x


@pytest.mark.parametrize('s',[0.,.000062])
def test_first_contacts_and_lift(grid,s):
    m=surface.Surface(flow.Frame(grid,s))
    r=grid.rim
    x=boundary(grid).reshape(-1,3)
    images=m.images(x)
    for chart,target in (('central',0.),('outer',np.sqrt(3.)),('outer',-np.sqrt(3.))):
        Q,J,valid=images[chart]
        contact=(abs(Q[:,0])<1.e-14)&(abs(Q[:,1]-target)<1.e-14)&(abs(Q[:,2])<1.e-4)
        assert contact.sum()==2 and valid[contact].all()
        side=np.sign(x[contact,0])
        speed=r.atlas.throat.v if chart=='central' else r.pair.gamma**2*r.pair.v
        assert_allclose(Q[contact,2],-side*speed*s,atol=1.e-18)
        if chart=='central':assert not images['outer'][2][contact].any()
        if s==0.:np.testing.assert_array_equal(Q[contact][0],Q[contact][1])
    P,J,valid=images['central']
    sel=valid&r.meridian(x@grid.basis[1:,1:])[3]
    sel&=np.hypot(P[:,0],P[:,1])<r.pair.R-1.e-13
    assert sel.sum()>100
    q,j=surface.inset.jets(grid,s,x[sel])[:2]
    assert_allclose(P[sel],q,atol=3.e-14)
    assert_allclose(J[sel],j[:,1:,1:],atol=5.e-13)


@pytest.mark.parametrize('d',[0.,.001,.01,.02,.04])
def test_perturbed_face_coverage_including_periodic_seam(grid,d):
    x=boundary(grid)
    x+=np.random.default_rng(14).normal(size=x.shape)*d
    m=surface.Surface(flow.Frame(grid,0.))
    covered=np.zeros(x.shape[:2],bool)
    for q,J,valid in m.images(x.reshape(-1,3)).values():
        assert np.all(np.linalg.det(J[valid])<0.)
        v=valid.reshape(covered.shape)
        edge=v&np.roll(v,-1,axis=0)
        covered|=edge&np.roll(edge,-1,axis=1)
    assert covered.all()


def test_jacobian_inverse_and_virtual_work(grid):
    m=surface.Surface(flow.Frame(grid,.000062))
    rng=np.random.default_rng(89)
    x=boundary(grid).reshape(-1,3)
    x+=rng.normal(scale=.002,size=x.shape)
    p=rng.normal(size=x.shape)
    v=rng.normal(size=x.shape)
    base=m.images(x)
    next_point=x+v*1.e-4
    target=m.images(next_point)
    shifted=x.copy()
    shifted[:,2]+=2*m.period
    other=m.images(shifted)
    for key,(q,J,valid) in base.items():
        a,b,w=other[key]
        assert_allclose(a,q,atol=1.e-13)
        assert_allclose(b,J,atol=3.e-12)
        np.testing.assert_array_equal(w,valid)
        z,_,live=target[key]
        j=valid&live
        out=m.inverse(key,x[j],z[j])
        assert_allclose(out,next_point[j],atol=1.e-13)
        V,P=surface.material(v[j],p[j],J[j])
        assert_allclose((v[j]*p[j]).sum(-1),(V*P).sum(-1),atol=8.e-14)
        u,r=surface.material(V,P,J[j],inverse=True)
        assert_allclose(u,v[j],atol=1.e-14)
        assert_allclose(r,p[j],atol=1.e-14)
    eps=1.e-7
    for i in range(3):
        h=eps*np.eye(3)[i]
        plus,minus=m.images(x+h),m.images(x-h)
        for key,(_,J,valid) in base.items():
            a,_,u=plus[key]
            b,_,w=minus[key]
            sel=valid&u&w
            assert_allclose((a[sel]-b[sel])/(2*eps),J[sel,:,i],atol=3.e-8)
