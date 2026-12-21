"""Periodic transport across worker slabs, cell knots and the angular seam."""
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from . import impact_stationary as st, impact_stationary_heat as heat
else:
    import impact_stationary as st, impact_stationary_heat as heat


def test_ordered_heat_paths(monkeypatch):
    rng=np.random.default_rng(273)
    n,nz=32,37
    h=.0625
    g=SimpleNamespace(size=n,nz=nz,origin=np.array([-1.,-1.,0.]),dx=h,
                      rim=SimpleNamespace(h=.3),G=np.empty((n,n,nz,4,4)))
    x=rng.uniform([5.,5.,0.],[26.,26.,nz],size=(4096,3))
    y=x+rng.uniform([-3.,-3.,-1.2],[3.,3.,1.2],size=x.shape)
    x[:4]=[[6.5,7.5,3.5],[6.,7.,36.8],[5.,6.,.3],[8.,11.,26.5]]
    y[:4]=[[8.5,9.5,22.5],[6.,7.,37.8],[5.,6.,-.7],[8.,11.,4.5]]
    x,y=g.origin+h*x,g.origin+h*y
    J=rng.normal(size=x.shape)*10.**rng.uniform(-12.,.1,size=(len(x),1))
    J[9::389]=0.
    bonds=[(x,y,J),(y[:117],x[:117],-J[:117])]
    monkeypatch.setenv('PORTAL_NR_V17_BACKEND','reference')
    expected=st._heat_path(g,bonds)
    monkeypatch.delenv('PORTAL_NR_V17_BACKEND')
    actual=st._heat_path(g,bonds)
    np.testing.assert_array_equal(actual.view(np.uint64),expected.view(np.uint64))

    # Each slab sees exactly the same contributions in the same order.
    origin=g.origin-np.array([0.,0.,3*h])
    ref=np.zeros((n,n,nz+6,3,3))
    st.cs._periodic_paths(ref,x,y,J,origin,h,.7)
    for workers in (1,3,7):
        out=np.zeros_like(ref)
        ptr,jobs=heat._bins(out.shape,x,y,origin,h,workers)
        heat._deposit(out,x,y,J,origin,h,.7,ptr,jobs)
        np.testing.assert_array_equal(out.view(np.uint64),ref.view(np.uint64))


def test_domain_check_precedes_parallel_output():
    x=np.full((2048,3),4.)
    y=x+.1
    J=np.ones_like(x)
    x[-1,0]=0.
    out=np.zeros((12,12,18,3,3))
    assert not heat.deposit(out,x,y,J,np.zeros(3),1.,1.)
    assert not out.any()
    with pytest.raises(ArithmeticError,match='bond outside'):
        st.cs._periodic_paths(out,x,y,J,np.zeros(3),1.,1.)


@pytest.mark.parametrize("n",[17,18])
def test_lifted_thermal_paths(n,monkeypatch):
    """Independent wide lattice, then fold. Never wrap the displacement."""
    if __package__:from . import impact_stationary_heat_gpu as gpu
    else:import impact_stationary_heat_gpu as gpu
    g=SimpleNamespace(size=14,nz=n,dx=1.,origin=np.zeros(3),rim=SimpleNamespace(h=1.))
    rng=np.random.default_rng(n)
    x=rng.uniform([3.,3.,0.],[10.,10.,n],size=(3600,3))
    y=x+rng.uniform(-.6,.6,x.shape)
    J=rng.normal(size=x.shape)
    # Small positive and negative overruns, full turns, opposite turns,
    # halo boundaries, tangential motion and partial worker tiles.
    x[:8,2]=[n-.001,.001,1.,n-1.,.5,n-.5,2.,n-2.]
    y[:8,2]=[n+1.506,-2.507,2*n+2.,-n-2.,-2.5,n+1.5,n+4.,-6.]
    paths=[(x,y,J)]
    wide=np.zeros((14,14,5*n,3,3))
    st.cs._periodic_paths(wide,x,y,J,np.array([0.,0.,-2.*n]),1.,1.)
    folded=wide.reshape(14,14,5,n,3,3).sum(2)
    expected=.5*(folded+folded.swapaxes(-1,-2))
    monkeypatch.setenv('PORTAL_NR_V17_BACKEND','reference')
    ref=st._heat_path(g,paths)
    np.testing.assert_allclose(ref[...,1:,1:],expected,atol=3.e-13,rtol=2.e-13)
    virial=-J.T@(y-x)
    np.testing.assert_allclose(expected.sum((0,1,2)),.5*(virial+virial.T),atol=1.e-12)
    origin=np.array([0.,0.,-3.])
    raw=np.zeros((14,14,n+6,3,3))
    st.cs._periodic_paths(raw,x,y,J,origin,1.,1.)
    for workers in (1,3,7):
        out=np.zeros_like(raw)
        ptr,jobs=heat._bins(out.shape,x,y,origin,1.,workers)
        heat._deposit(out,x,y,J,origin,1.,1.,ptr,jobs)
        np.testing.assert_array_equal(out.view(np.uint64),raw.view(np.uint64))
    actual=gpu.stress(g,paths)
    assert actual is not None
    np.testing.assert_array_equal(actual.view(np.uint64),ref.view(np.uint64))
