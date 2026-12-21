import numpy as np
import pytest

if __package__:
    from . import impact_stationary_viscosity as op,impact_stationary_grid as sg
else:
    import impact_stationary_viscosity as op,impact_stationary_grid as sg


@pytest.mark.parametrize('face_max',[False,True])
def test_local_cones_flux_symmetry(face_max):
    rng=np.random.default_rng(342)
    shape=(7,8,6)
    E=np.broadcast_to(np.eye(4),shape+(4,4)).copy()
    E[...,1:,:]+=.075*rng.normal(size=shape+(3,4))
    G=E.swapaxes(-1,-2)@np.diag([-1.,1.,1.,1.])@E
    u=np.zeros_like(G)
    live=np.zeros(shape,bool)
    live[1:-1,1:-1,1:-1]=True
    lap=op.FaceOperator(.9,face_max=face_max)
    lap.prepare(G,u,live)
    assert lap.peak==pytest.approx(np.hypot(.9,.5*sg.speed(G[live])))
    one=np.ones_like(u)
    lap(one,u,live,False,20.)
    assert not u.any()
    a,b=rng.normal(size=(2,)+u.shape)
    a[~live]=b[~live]=0.
    a+=a.swapaxes(-1,-2)
    b+=b.swapaxes(-1,-2)
    y,z=np.zeros_like(a),np.zeros_like(a)
    lap(a,y,live,False,.9)
    lap(b,z,live,False,.9)
    np.testing.assert_allclose(np.sum(y*b),np.sum(z*a),rtol=1.e-12)
    assert np.sum(a*y)<0.


def test_constant_speed_and_invalid_signature():
    G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(6,7,8,4,4)).copy()
    mask=np.ones(G.shape[:3],bool)
    lap=op.FaceOperator(1.1)
    lap.prepare(G,np.zeros_like(G),mask)
    y=np.zeros_like(G)
    z=y.copy()
    a=np.random.default_rng(1935).normal(size=G.shape)
    lap(a,y,mask,False,1.1)
    sg._lap(a,z,mask,False,np.hypot(1.1,.5*np.sqrt(3)))
    np.testing.assert_allclose(y,z,atol=1.e-14)
    G[1,2,3,2,2]=-1.
    with pytest.raises(ArithmeticError):lap.prepare(G,np.zeros_like(G),mask)

