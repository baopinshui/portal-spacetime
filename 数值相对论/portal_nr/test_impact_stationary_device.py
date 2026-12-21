"""Compare GPU corner quadrature to the independent variational assembly."""
import numpy as np
import pytest

if __package__:
    from . import impact_stationary_elements as el,impact_stationary_flow as flow
    from . import impact_stationary_device as device
else:
    import impact_stationary_elements as el,impact_stationary_flow as flow
    import impact_stationary_device as device


@pytest.fixture(scope='module')
def material():
    if not device.cp.is_available():pytest.skip('requires CUDA')
    bg=el.base.bg
    g=bg.Collar(bg.bridge.Rim(slicing=el.clock()),n=8,nz=24,guard=14,s=0.)
    m=el.Solid(g,flow.Frame(g,0.),n=9,grading=.35)
    m.device=device.Quadrature(m)
    return m


@pytest.mark.parametrize('force',[False,True])
def test_quadrature_including_seam_and_boundary(material,force):
    m=material
    rng=np.random.default_rng(7423)
    X,P,e=m.state0
    X=X+.001*rng.normal(size=X.shape)
    P=P+.08*rng.normal(size=P.shape)
    e=e+rng.uniform(.01,.08,size=e.shape)
    g=np.broadcast_to(m.g0,e.shape+(4,4)).copy()
    h=.001*rng.normal(size=g.shape)
    g+=h+h.swapaxes(-1,-2)
    corners=m.corners(X)
    ref=m._mass(g,corners,e)
    expected=m._action(g,corners,P,e,ref,force)
    bounds=m._bounds(g,X,expected[0],corners)
    pair,mass=m._assemble(X,g,e)
    v,a,f,info=m._finish(g,X,pair,P,e,mass,force)
    for x,y in zip((*mass,v,*a),(*ref,expected[0],*expected[1])):
        np.testing.assert_array_equal(x,y)
    if force:np.testing.assert_array_equal(f,expected[2])
    else:assert f is None
    for key,val in bounds.items():
        assert info[key]==pytest.approx(val,abs=0.,rel=2.e-15)


def test_hot_high_boost_uses_same_clock(material):
    m=material
    X,P,e=m.state0
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),e.shape+(4,4))
    pair,mass=m._assemble(X,g,e)
    v=np.zeros_like(P)
    v[...,2]=.99995
    P=el.mat.momentum(g,v,*mass)
    v,tau=el.mat._kernels.kinematics(g,P,*mass)
    assert np.max(tau)<1./64.
    assert m.device.finish(pair,v,tau,e,False) is None
    _,result,_,_=m._finish(g,X,pair,P,e,mass,False)
    _,ref,_=m._action(g,m.corners(X),P,e,mass,False)
    for x,y in zip(result,ref):np.testing.assert_array_equal(x,y)


def test_invalid_quadrature_data_are_rejected(material):
    m=material
    X,P,e=m.state0
    with pytest.raises(ValueError,match='shape'):m._assemble(X[:0],m.g0,e[:0])
    with pytest.raises(ValueError,match='energy'):m._assemble(X,m.g0,e-1.)
    with pytest.raises(ValueError,match='metric'):m._assemble(X,np.eye(4),e)
    x=X.copy()
    x[:,1,...,0]-=m.nodes[2]-m.nodes[0]
    with pytest.raises(ArithmeticError,match='folded'):m._assemble(x,m.g0,e)


def test_parallel_certificates_keep_the_fold_exception(monkeypatch):
    monkeypatch.delenv('PORTAL_NR_V17_BACKEND',raising=False)
    nodes=np.arange(9,dtype=float)
    d=np.zeros((2,9,9,54,3))
    v=np.zeros_like(d)
    assert el.base._cell_bounds(d,v,nodes,1.)==(1.,1.,0.)
    d[:,7,...,0]-=1.5
    with pytest.raises(ArithmeticError,match='folded'):
        el.base._cell_bounds(d,v,nodes,1.)
