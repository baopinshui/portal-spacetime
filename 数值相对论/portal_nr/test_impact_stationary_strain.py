"""Directional monitor against dense generalized symmetric eigenproblems."""
import json

import numpy as np
import pytest
from scipy.linalg import eigvalsh

if __package__:
    from .impact_stationary_strain import measure
else:
    from impact_stationary_strain import measure


def _fields(shape):
    G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),shape+(4,4)).copy()
    return G,np.zeros_like(G),np.zeros_like(G),np.zeros_like(G),np.ones(shape,bool)


def test_random_nonorthogonal_reference_and_shift():
    rng=np.random.default_rng(341)
    G,V,u,w,mask=_fields((5,7,8))
    mask[::2,1::2]=False
    for a in (G,V,u,w):
        a[...] = rng.normal(size=a.shape)
        a[...] = a+a.swapaxes(-1,-2)
    for a in (G,u):
        s=a[...,1:,1:]
        s[...] = s@s.swapaxes(-1,-2)+.2*np.eye(3)
    u-=G
    for a in (G,V,u,w):a[~mask]=np.nan
    r=measure(G,V,u,w,mask)
    json.dumps(r,allow_nan=False)
    g0=G[mask,1:,1:]
    g=(G+u)[mask,1:,1:]
    v=(V+w)[mask,1:,1:]
    low=[eigvalsh(a,b)[0] for a,b in zip(g,g0)]
    fast=[eigvalsh(-a,b)[-1] for a,b in zip(v,g)]
    assert r['min_relative_metric']==pytest.approx(min(low),rel=2.e-12)
    assert r['max_contraction']==pytest.approx(max(fast),rel=2.e-12)
    assert r['min_index']==np.argwhere(mask)[np.argmin(low)].tolist()
    assert r['rate_index']==np.argwhere(mask)[np.argmax(fast)].tolist()


def test_volume_growth_hides_oblique_contraction():
    G,V,u,w,mask=_fields((2,3,4))
    q=np.array([.6,.8,0.])
    u[0,1,3,1:,1:]=4.*np.eye(3)-4.9*np.outer(q,q)
    V[1,0,2,1:,1:]=12.*np.eye(3)
    w[1,0,2,1:,1:]=-17.*np.outer(q,q)
    r=measure(G,V,u,w,mask)
    assert r['min_relative_metric']==pytest.approx(.1)
    assert r['min_index']==[0,1,3]
    assert r['max_contraction']==pytest.approx(5.)
    assert r['rate_index']==[1,0,2]


def test_extreme_aspect_ratio_and_repeated_root():
    G,V,u,w,mask=_fields((1,1,1))
    G[...,1:,1:]=np.diag([1.e-20,1.,1.e20])
    u[...,2,2]=-1.+2.**-48
    w[...,1:,1:]=np.diag([-3.e-20,-3.*2.**-48,1.e21])
    r=measure(G,V,u,w,mask)
    assert r['min_relative_metric']==pytest.approx(2.**-48,rel=2.e-14,abs=0.)
    assert r['max_contraction']==pytest.approx(3.,rel=2.e-14)
    assert measure(G,-G,G,G+G,mask)['max_contraction']==0.


@pytest.mark.parametrize('index',[0,1,2,3])
def test_nonfinite_active_data_is_invalid(index):
    fields=_fields((2,1,2))
    fields[index][0,0,0,3,3]=np.nan
    with pytest.raises(ArithmeticError):measure(*fields)


def test_singular_live_or_reference_is_invalid():
    G,V,u,w,mask=_fields((1,2,1))
    u[0,1,0,1,2]=u[0,1,0,2,1]=1.
    with pytest.raises(ArithmeticError):measure(G,V,u,w,mask)
    with pytest.raises(ArithmeticError):measure(G+u,V,-u,w,mask)
    with pytest.raises(ValueError):measure(G,V,u,w,~mask)
