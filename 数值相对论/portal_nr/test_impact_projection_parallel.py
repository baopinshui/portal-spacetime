"""CPU transfer equivalence across sparse, full and simultaneous donors."""
import numpy as np
import pytest
import numba
if __package__:
    from . import impact_projection as p
else:
    import impact_projection as p


def simultaneous(seed=322):
    rng=np.random.default_rng(seed)
    g=rng.normal(size=(12,11,13,4,4))
    g+=g.swapaxes(-1,-2)
    # All seven-point neighborhoods overlap. Include knots, negative
    # coordinates, and duplicate donors with different stresses.
    origin=np.array([-3.,-5.,-9.])
    x=(3.+rng.random((257,3))*4.)*.125+origin
    x[12:46]=np.array([3.5,4.5,5.5])*.125+origin
    s=rng.normal(size=(len(x),4,4))
    return g,x,.125,origin,s


@pytest.mark.parametrize('case',['symmetric','nonsymmetric','skew_seed','sparse'])
def test_deterministic_accumulation(case):
    g,x,h,origin,s=simultaneous()
    if case in ('symmetric','skew_seed'):s+=s.swapaxes(-1,-2)
    if case=='skew_seed':g[4,5,6,1,3]+=.125
    if case=='sparse':
        s[::2]=0.
        s[:,1:]=0.
    result=g.copy()
    p.scatter(result,x,h,origin,s)
    serial=g.copy()
    for t in range(len(x)):
        p.scatter(serial,x[t:t+1],h,origin,s[t:t+1])
    np.testing.assert_array_equal(result,serial)
    if case=='symmetric':
        np.testing.assert_array_equal(result,result.swapaxes(-1,-2))
    np.testing.assert_allclose((result-g).sum(axis=(0,1,2)),s.sum(axis=0),
                               atol=1.e-13,rtol=1.e-13)


def test_weighted_derivatives_are_thread_independent():
    g,x,h,origin,s=simultaneous()
    count=numba.get_num_threads()
    try:
        a=g.copy()
        p.scatter(a,x,h,origin,s)
        y,dy=p.gather(g,x,h,origin)
        numba.set_num_threads(1)
        b=g.copy()
        p.scatter(b,x,h,origin,s)
        z,dz=p.gather(g,x,h,origin)
        for j,k in ((a,b),(y,z),(dy,dz)):
            np.testing.assert_array_equal(j,k)
        np.testing.assert_allclose((y*s).sum(),((a-g)*g).sum(),rtol=1.e-13,atol=1.e-13)
    finally:numba.set_num_threads(count)


def test_missing_donor_error_precedes_assembly():
    g,x,h,origin,s=simultaneous()
    x[-1]=origin
    backup=g.copy()
    with pytest.raises(ArithmeticError):p.scatter(g,x,h,origin,s)
    np.testing.assert_array_equal(g,backup)
    with pytest.raises(ArithmeticError):p.gather(g,x,h,origin)
