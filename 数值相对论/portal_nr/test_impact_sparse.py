import numpy as np
import pytest
if __package__:
    from . import impact_sparse as sp, impact_contact as ct
else:
    import impact_sparse as sp, impact_contact as ct


@pytest.mark.parametrize('seed',range(3))
def test_projection(seed):
    rng=np.random.default_rng(seed)
    n=82
    ids=np.stack([np.r_[i,41+rng.choice(41,3,replace=False)] for i in range(41)])
    weights=np.column_stack((np.ones(41),-rng.dirichlet(np.ones(3),41)))
    normal=np.tile([0.,0.,1.],(len(ids),1))
    d=rng.normal(size=n)*1.e-4
    S=np.exp(rng.normal(size=n))
    gap=rng.uniform(-2.e-4,1.e-4,len(ids))
    good=np.zeros((n,3))
    good[:,2]=d
    expected=ct.project(None,good,S[:,None,None]*np.eye(3),(ids,weights,normal,gap))[0]
    for hint in (None,expected>0.,np.ones(len(ids),bool)):
        x=d.copy()
        f,err=sp.project(x,S,ids,weights,gap,hint)
        assert err<2.e-14
        np.testing.assert_allclose(x,good[:,2],rtol=1.e-11,atol=1.e-16)
        np.testing.assert_allclose(f,expected,rtol=1.e-11,atol=1.e-16)


def test_dependent_support_hint():
    d=np.zeros(4)
    ids=np.array([[0,1,2,3]]*2)
    W=np.array([[1.,-1.,0.,0.]]*2)
    f,e=sp.project(d,np.ones(4),ids,W,np.array([-1.,-2.]),np.ones(2,bool))
    np.testing.assert_allclose(d,[1.,-1.,0.,0.])
    np.testing.assert_allclose(f,[0.,1.])
    assert e<1.e-14


def test_large_disjoint_and_overlapping():
    n=5100
    ids=np.arange(4*n).reshape(n,4)
    ids[-1,1]=ids[0,1]
    w=np.tile([1.,-.5,-.25,-.25],(n,1))
    d=np.zeros(4*n)
    f,e=sp.project(d,np.ones(len(d)),ids,w,-np.ones(n))
    assert e<1.e-14 and (f>0.).all()
    np.testing.assert_allclose((d[ids]*w).sum(1),1.,rtol=2.e-14)
    assert abs(d.sum())<1.e-12
