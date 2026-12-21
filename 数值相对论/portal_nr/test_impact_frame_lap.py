"""Dissipate increments in the initial spatial frame, including on 2:1 blocks."""
from types import SimpleNamespace as NS
import numpy as np
import pytest
if __package__:
    from . import impact_cartesian_amr as amr,impact_stationary_grid as sg
else:
    import impact_cartesian_amr as amr,impact_stationary_grid as sg


def geometry():
    x,y,z=np.indices((6,7,8))
    L=np.broadcast_to(np.eye(3),x.shape+(3,3)).copy()
    L[...,0,0]=1.+.1*x*x
    L[...,1,1]=.45+.04*y
    L[...,2,2]=1.8+.25*np.cos(np.pi*z/4.)
    L[...,1,0]=.04*x
    L[...,2,0]=.12*y
    G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),x.shape+(4,4)).copy()
    G[...,1:,1:]=L@L.swapaxes(-1,-2)
    return G,L,np.ones(x.shape,bool)


@pytest.mark.parametrize('periodic',[True,False])
def test_dissipation_commutes_with_fixed_frame(periodic):
    G,L,m=geometry()
    frame=sg.StrainLaplacian(G)
    q=np.random.default_rng(12).normal(size=G.shape)
    q+=q.swapaxes(-1,-2)
    y,z=np.zeros_like(q),np.zeros_like(q)
    sg._lap(q,y,m,periodic,.3)
    frame(frame.transform(q,L),z,m,periodic,.3)
    np.testing.assert_allclose(z,frame.transform(y,L),atol=4.e-14)
    z.fill(0.)
    frame(G,z,m,periodic,1.)
    assert abs(z).max()<1.e-13


def test_compression_indicator_full_period_and_excision():
    G,_,m=geometry()
    f=NS(G=G,active=m,chart=0)
    u=np.zeros_like(G)
    u[:,:,0,2,2]=-.75*G[:,:,0,2,2]
    u[1,1,1]=np.nan
    m[1,1,1]=False
    q=amr.compression_score(f,u)
    assert q[1,1,1]==0.
    np.testing.assert_allclose(q[:,:,-1],np.log(2.))
    assert np.isfinite(q).all()
    f.chart=3
    assert not amr.compression_score(f,u)[:,:,-1].any()
    u[0,0,1,2,2]=-G[0,0,1,2,2]
    with pytest.raises(ArithmeticError):amr.compression_score(f,u)

