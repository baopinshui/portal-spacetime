"""Exact connected Cartesian footprint of a finite angular label."""
import numpy as np
import pytest
if __package__:
    from .impact_stationary_line import integrate
else:
    from impact_stationary_line import integrate


def stencil(x,d,active):
    idx,w=integrate(x,d,active)
    assert idx.shape==w.shape and len(idx)==len(x)
    assert np.all(w>=0.) and np.all(active.ravel()[idx])
    for i,u in zip(idx,w):
        assert len(np.unique(i[u>0.]))==np.count_nonzero(u)
    np.testing.assert_allclose(w.sum(1),1.,atol=1.e-15,rtol=0.)
    lattice=np.stack(np.unravel_index(idx,active.shape),axis=-1)
    np.testing.assert_allclose(np.einsum('ij,ijk->ik',w,lattice),x,atol=1.e-14,rtol=0.)
    return idx,w


def test_piecewise_cubic_exact_and_reversed():
    rng=np.random.default_rng(124)
    x=rng.uniform(5.,8.,(60,3))
    d=rng.uniform(-8.,8.,x.shape)
    active=np.ones((15,14,15),bool)
    i,w=stencil(x,d,active)
    j,z=stencil(x,-d,active)
    f=rng.normal(size=active.shape)
    observed=(f.ravel()[i]*w).sum(1)
    np.testing.assert_allclose(observed,(f.ravel()[j]*z).sum(1),atol=1.e-14,rtol=0.)
    # Independent cell breakpoints and a higher-order Gauss rule.
    q,r=np.polynomial.legendre.leggauss(6)
    expected=[]
    for p,v in zip(x,d):
        t=(np.arange(15)[:,None]-p)/v
        knots=np.sort(np.r_[-.5,t[abs(t)<.5],.5])
        width=np.diff(knots)
        y=p+v*(knots[:-1,None]+.5*width[:,None]*(1.+q))[...,None]
        a=np.floor(y).astype(int)
        frac=y-a
        total=0.
        for b in np.ndindex(2,2,2):
            support=np.where(np.array(b),frac,1.-frac).prod(-1)
            value=f[tuple((a+b).transpose(2,0,1))]
            total+=np.sum(.5*width[:,None]*r*value*support)
        expected.append(total)
    np.testing.assert_allclose(observed,expected,atol=3.e-15,rtol=1.e-14)


def test_nearest_hole_limits_both_directions_without_skipping():
    live=np.ones((17,5,5),bool)
    live[9]=False
    x=np.array([[6.25,2.5,2.5],[8.,2.4,2.4],[11.,2.,2.]])
    d=np.array([[14.,0.,0.],[8.,0.,0.],[-10.,0.,0.]])
    idx,w=stencil(x,d,live)
    i=np.unravel_index(idx,live.shape)[0]
    # Left connected endpoint is 8. A centered row at 6.25 spans
    # [4.5,8]. A center directly on the endpoint retains point values.
    assert set(i[0,w[0]>0.])=={4,5,6,7,8}
    assert set(i[1,w[1]>0.])=={8}
    assert set(i[2,w[2]>0.])=={10,11,12}
    assert w[0,i[0]==4].sum()==pytest.approx(.125/3.5)
    with pytest.raises(ValueError,match='active'):
        integrate([[9.,2.,2.]],[[1.,0.,0.]],live)


def test_faces_diagonals_and_zero_extent():
    active=np.ones((8,8,8),bool)
    active[1,0,0]=False
    x=np.array([[2.,2.,2.],[1.,1.,1.],[0.,3.,4.],[7.,2.,2.],[4.,3.,3.]])
    d=np.array([[4.,4.,4.],[0.,0.,0.],[5.,1.,1.],[0.,3.,1.],[0.,0.,0.]])
    i,w=stencil(x,d,active)
    assert (w[2]>0.).sum()==1
    assert (w[4]>0.).sum()==1
    # A complete diagonal's trilinear product integrates analytically.
    a=np.ones((10,10,10),bool)
    x=np.array([[5.,5.,5.]])
    d=np.array([[6.,6.,6.]])
    i,w=stencil(x,d,a)
    xyz=np.stack(np.unravel_index(i,a.shape),axis=-1)
    assert (w*xyz.prod(-1)).sum()==pytest.approx(125.+15.*3.)


def test_boundaries_and_input_checks():
    a=np.ones((4,3,5),bool)
    i,w=integrate(np.empty((0,3)),np.empty((0,3)),a)
    assert i.size==w.size==0
    with pytest.raises(ValueError):integrate([[.1,-.1,1.]],[[1.,2.,3.]],a)
    with pytest.raises(ValueError):integrate([[.1,.1,1.]],[[1.,np.nan,3.]],a)
