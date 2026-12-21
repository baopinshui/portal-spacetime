"""Volume-bond path integration and balance checks independent of CUDA."""
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from . import impact_bond as bond,impact_mesh as mesh
else:
    import impact_bond as bond
    import impact_mesh as mesh


def _weights(shape,x):
    def weight(t):
        d=abs(t)
        return np.where(d<=.5,.75-d*d,.5*np.maximum(1.5-d,0.)**2)
    return np.prod([weight(i-x[j]) for j,i in enumerate(np.indices(shape))],axis=0)


@pytest.mark.parametrize('x,y',[
    ([4.,3.,2.],[4.,3.,4.8]),
    ([3.5,4.5,3.5],[1.5,2.5,3.5]),
    ([1.7,3.1,5.8],[5.8,1.6,1.1]),
    ([4.5,4.5,4.5],[3.7,2.1,1.7]),
])
def test_path_integral_and_endpoint_divergence(x,y):
    x,y=np.array(x),np.array(y)
    f=np.array([2.,1.,-.4])
    r=y-x
    shape=(9,9,9)
    tensor=np.outer(f,r)
    def flux(origin):
        a=np.zeros(shape+(3,3))
        bond._path(a,x,y,f,1.,origin,1.)
        return a+_weights(shape,x-origin)[...,None,None]*tensor
    # Use high-order integration with independently enumerated spline knots.
    knots=[0.,1.]
    for p,v in zip(x,r):
        if v!=0.:
            knots.extend(u for u in (np.arange(9)+.5-p)/v if 0.<u<1.)
    knots=sorted(set(knots))
    exact=np.zeros(shape)
    s,w=np.polynomial.legendre.leggauss(9)
    for left,right in zip(knots,knots[1:]):
        for t,q in zip(left+.5*(right-left)*(s+1.),.5*(right-left)*w):
            exact+=q*_weights(shape,x+t*r)
    actual=flux(np.zeros(3))
    np.testing.assert_allclose(actual,exact[...,None,None]*tensor,atol=2.e-15)
    np.testing.assert_allclose(actual.sum(axis=(0,1,2)),tensor,atol=8.e-15)
    # Continuous spline divergence of the full bond must recover the two
    # endpoint impulses, including across multiple simultaneous knot hits.
    div=np.zeros(shape+(3,))
    h=1.e-5
    for i,e in enumerate(np.eye(3)*h):
        div+=(flux(e)[...,i]-flux(-e)[...,i])/(2*h)
    np.testing.assert_allclose(div,(_weights(shape,x)-_weights(shape,y))[...,None]*f,atol=2.e-9)


def test_corrected_stress_is_balanced_and_spatial_only():
    m=mesh.Volume()
    shape=(43,37,23)
    origin=np.array([-.084,np.sqrt(3.)-.06,-.044])
    c=SimpleNamespace(material=m,pair=m.pair,mesh=m.mesh,origin=origin,
                      xyz=np.empty(shape+(3,)),state=(np.zeros(shape+(4,4)),))
    D=np.zeros_like(m.p0)
    face=np.zeros(m.mesh.surface+(3,))
    ref=SimpleNamespace(dQ=m.ref.dQ.copy())
    a=bond.correction(c,0.,D,face,ref,m.x+D)
    assert not a.any()
    ref.dQ[0,0,1,1,0,2,2]+=.01
    face[0,0,1,1,2]+=1.e-4
    stats={}
    a=bond.correction(c,0.,D,face,ref,m.x+D,stats=stats)
    assert not a[...,0,:].any() and not a[...,:,0].any()
    np.testing.assert_array_equal(a,a.swapaxes(-2,-1))
    assert stats['peak']>0. and stats['skew_peak']>0.
    assert stats['integral_peak']<1.e-17
    # A supplied off-diagonal torque enters before symmetrization and stats.
    surface=np.zeros(shape+(3,3))
    surface[2,2,2,0,2]=2.
    before=surface.copy()
    b=bond.correction(c,0.,D,face,ref,m.x+D,raw_add=surface,stats=stats)
    np.testing.assert_array_equal(before,surface)
    expected=a.copy()
    expected[2,2,2,1,3]+=1.
    expected[2,2,2,3,1]+=1.
    np.testing.assert_array_equal(b,expected)
    assert stats['skew_peak']==1.
    assert stats['integral_peak']==pytest.approx(c.mesh.dx**3)
    with pytest.raises(ValueError):
        bond.correction(c,0.,D,face,ref,m.x+D,raw_add=surface[:1])
