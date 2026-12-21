"""End-to-end device checks for collision direction, certificate and thermal impulse."""
import numpy as np
import pytest

if __package__:
    from . import impact_stationary_elements as el,impact_stationary_flow as flow
    from . import impact_stationary_device as dev,impact_heat_wave as cpu,impact_stationary_hot as hot
else:
    import impact_stationary_elements as el,impact_stationary_flow as flow
    import impact_stationary_device as dev,impact_heat_wave as cpu,impact_stationary_hot as hot


@pytest.fixture(scope='module')
def data():
    if not dev.cp.is_available():pytest.skip('requires CUDA')
    bg=el.base.bg
    collar=bg.Collar(bg.bridge.Rim(slicing=el.clock()),n=8,nz=36,guard=14,s=0.)
    m=el.Solid(collar,flow.Frame(collar,0.),n=11,grading=.45)
    if m.device is None:m.device=dev.Quadrature(m)
    X,P,e=m.state0
    rng=np.random.default_rng(603)
    X=X+.0005*rng.normal(size=X.shape)
    P=P+.03*rng.normal(size=P.shape)
    e=e+.1*rng.random(size=e.shape)
    g=np.broadcast_to(m.g0,e.shape+(4,4)).copy()
    h=.0005*rng.normal(size=g.shape)
    g+=h+h.swapaxes(-1,-2)
    pair,mass=m._assemble(X,g,e)
    return m,X,P,g,pair,mass


def test_material_device_inversion_and_geometry(data):
    m,X,P,g,pair,mass=data
    gpu=m.device
    vel,tau=gpu.inverse(pair,P,mass)
    v,h=el.mat._kernels.kinematics(g,P,*mass)
    np.testing.assert_array_equal(vel.get(),v)
    np.testing.assert_array_equal(tau.get(),h)
    np.testing.assert_array_equal(gpu.direction(m,X),m.deformation(X)[0])
    expected=m.cell_rates(X,v)
    assert gpu.cells(pair,vel)==expected
    cut=821
    count=2*(m.n-1)**2*m.nz
    a,b=[gpu._cell_slab(pair,vel,start,n) for start,n in ((0,cut),(cut,count-cut))]
    assert min(a[0],b[0])==expected['cell_volume_lower']
    assert min(a[1],b[1])==expected['cell_corner_ratio']
    assert max(a[2],b[2])==expected['cell_rate']


def test_cell_interior_fold_still_raises(data):
    m,X,P,g,pair,mass=data
    vel,_=m.device.inverse(pair,P,mass)
    d=np.zeros_like(X)
    d[:,3,...,0]=-1.
    with pytest.raises(ArithmeticError,match='folded trilinear'):
        m.device.cells((dev.cp.asarray(d),pair[1]),vel)
    with pytest.raises(ArithmeticError,match='folded periodic'):
        m.device.direction(m,d+m.xyz)


@pytest.mark.parametrize('length',[.0004,.5])
def test_first_edge_thermal_or_multiedge_fallback(data,length):
    m,X,P,g,pair,mass=data
    shape=P.shape[:-1]
    sign=np.broadcast_to(m.sign,shape).ravel()
    G=g.reshape(-1,4,4)
    x=X.reshape(-1,3)
    p=P.reshape(-1,3)*sign[:,None]
    V=np.broadcast_to(m.vol,shape).ravel()
    M=mass.D.reshape(-1,3,3)*sign[:,None,None]
    B=mass.b.reshape(-1,3)*sign[:,None]
    R=mass.r.ravel()*sign
    bias=np.broadcast_to(m.bias,P.shape).reshape(-1,3)
    scale=m.basis.diagonal()[1:]
    old=cpu._report(12.,.001,m.state0.heat,length=length)
    new=old.copy()
    result=hot.step(G,p,(M,B,R),bias,V,x,shape[-3:],.012,new,scale,m.length,length)
    if length>.1:
        assert result is NotImplemented and new==old
        return
    target=cpu._step(G,p,M,B,R,bias,V,x,shape[-3:],.012,True,old,scale=scale,
                     period=m.length,length=length,absolute_work=True)
    for left,right in zip(target,result):
        np.testing.assert_array_equal(left,right)
    assert old==new

