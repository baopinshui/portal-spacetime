"""Differential and clock checks on the synchronized transverse foliation."""
from types import SimpleNamespace
import numpy as np
import pytest
if __package__:
    from . import impact_bridge_slicing as sc, impact_bridge_slicing_audit as verify
    from . import impact_bridge_exterior_map as em
else:
    import impact_bridge_slicing as sc, impact_bridge_slicing_audit as verify
    import impact_bridge_exterior_map as em


def test_common_first_events():
    a=sc.Slicing()
    p=a.atlas.pair
    np.testing.assert_allclose(a.s_ext,-.258,atol=1.e-15,rtol=0.)
    assert a.disk(0.,[0.,0.,0.])[0]==0.
    for xyz in p.rim_events(p.contact).reshape(-1,3):
        t,J,K=a.exterior(0.,xyz)
        np.testing.assert_allclose(a.atlas.clock(t),p.contact,atol=1.e-15,rtol=0.)
        np.testing.assert_array_equal(J,np.eye(4))
        assert not K.any()
    r=np.array([0.,a.inner,a.outer,1.8])
    f,b,c=a.profile(r)
    np.testing.assert_array_equal(f,[0.,0.,a.s_ext,a.s_ext])
    assert not b.any() and not c.any()
    x=np.linspace(0.,2.,101)
    for i,(pos,neg) in enumerate(zip(a.profile(x),a.profile(-x))):
        np.testing.assert_array_equal(pos,neg*(-1.)**i)
    with pytest.raises(ValueError,match='spacelike'):sc.Slicing(inner=1.,outer=1.4)


@pytest.mark.parametrize('shape',[(),(2,),(2,3,4)])
def test_jet_prefix_shapes_and_grid_basis(shape):
    s=sc.Slicing()
    r=sc.bridge.Rim(slicing=s)
    X=np.broadcast_to([.12,.15,.94],shape+(3,))
    for f in (s.disk,s.exterior,lambda t,x:s.collar(t,r,x)):
        t,J,K=f(.15,X)
        assert t.shape==shape and J.shape==shape+(4,4) and K.shape==shape+(4,4,4)
        np.testing.assert_array_equal(np.linalg.det(J),1.)
        np.testing.assert_allclose(K,K.swapaxes(-1,-2),atol=2.e-15)
    B=np.diag([1.,1.,1.,4.])
    grid=SimpleNamespace(rim=r,basis=B)
    u,L,M=s.collar(0.,grid,X@np.linalg.inv(B[1:,1:]))
    t,J,K=s.collar(0.,r,X)
    np.testing.assert_array_equal(t,u)
    np.testing.assert_allclose(L,np.linalg.inv(B)@J@B,atol=1.e-15)
    np.testing.assert_allclose(M[...,0,:,:],sc.at.tensor(K[...,0,:,:],B),atol=1.e-15)


def _derivative_test(f,x):
    e,J,K=f(x)
    for i,d in enumerate(1.e-6*np.eye(4)):
        plus,jp,_=f(x+d)
        minus,jm,_=f(x-d)
        np.testing.assert_allclose((plus-minus)/2.e-6,J[...,i],atol=2.e-9,rtol=5.e-9)
        np.testing.assert_allclose((jp-jm)/2.e-6,K[...,i],atol=8.e-8,rtol=1.e-8)


def test_collar_analytic_jets_without_double_bend():
    s=sc.Slicing()
    r=sc.bridge.Rim(slicing=s)
    X=np.array([[.120513,.14933,.9432],[-.11,-.151,1.25],
                [.433,.135,.93],[-.31,-.36,-.92]])
    def time(z):
        t,J,K=s.collar(z[:,0],r,z[:,1:])
        return np.column_stack((t,z[:,1:])),J,K
    _derivative_test(time,np.column_stack((np.full(4,-.01),X)))
    for point,host in zip(X,(1,-1,1,0)):
        def event(z):return s.collar_event(z[0],r,z[1:],host)
        z=np.r_[-.01,point]
        _derivative_test(event,z)
        for a,b in zip(event(z),r.event(z[0],z[1:],host)):
            np.testing.assert_allclose(a,b,atol=3.e-14,rtol=1.e-14)
        E,J,K=event(z)
        # At the identical chart point the analytic inverse cancels.
        I,H=sc.compose(J,K,*sc.at.inverse_jet(J,K))
        np.testing.assert_allclose(I,np.eye(4),atol=3.e-15)
        np.testing.assert_allclose(H,0.,atol=1.e-14)
        clock,Y,L,M=r.inverse(E,host)
        Y[2]-=np.rint((Y[2]-point[2])/(2.*np.pi*r.pair.R))*2.*np.pi*r.pair.R
        np.testing.assert_allclose(np.r_[clock,Y],z,atol=4.e-14,rtol=0.)
        I,H=sc.compose(J,K,L,M)
        np.testing.assert_allclose(I,np.eye(4),atol=2.e-14)
        # Here inverse() independently reconstructs the point. A single
        # ulp of height in the short ramp also changes the Hessian.
        np.testing.assert_allclose(H,0.,atol=1.e-12)


def test_nonstationary_y_inverse_jet():
    s=sc.Slicing()
    d=np.array([.3,.07,-.6,.4])
    A=np.diag([.1,.2,.3,.4])
    Y=.933
    t,L,M=s.jet(.17,Y,d,A,old=True)
    _,b,c=s.profile(Y)
    J=np.eye(4)
    J[0]-=b*d
    K=np.zeros((4,4,4))
    K[0]=-b*A-c*np.outer(d,d)
    i,h=sc.compose(J,K,L,M)
    np.testing.assert_allclose(i,np.eye(4),atol=3.e-15)
    np.testing.assert_allclose(h,0.,atol=3.e-15)


def test_lab_vacuum_and_disk_first_and_second_jets():
    s=sc.Slicing()
    r=sc.bridge.Rim(slicing=s)
    t=-.14
    Y=np.array([.91,.86,-.89,1.12])
    w=(em.W(r,t,Y)+np.array([-.063,.075,.69,.56]))*np.array([-1.,1.,-1.,1.])
    X=np.column_stack((np.full(4,t),np.array([.21,-1.89,2.07,-1.77]),Y,w))
    def lab(z):return s.lab_event(z[:,0],z[:,1:])
    _derivative_test(lab,X)
    E,J,K=lab(X)
    (T,Z),A,B,_=em.jets(r,t,w,Y,X[:,1])
    np.testing.assert_allclose(E[:,(0,3)],np.stack((T,Z),axis=-1),atol=2.e-14)
    np.testing.assert_allclose(J,A,atol=2.e-14)
    np.testing.assert_allclose(K[...,0],B,atol=2.e-13)
    inv=np.linalg.inv(J)
    margin=inv[:,0,0]**2-np.sum(inv[:,0,1:]**2,axis=1)
    assert margin.min()>=verify.exterior_bound(s)>0.
    for host in (0,-1):
        def disk(z):return s.disk_event(z[0],z[1:],host)
        _derivative_test(disk,np.array([t,.14,.76,.061]))


def test_spacelike_near_shoulder_and_outward_ramp():
    info=verify.survey(n=121)
    for k in ('inner_flat_min','outer_flat_min','curved_min_sampled'):
        assert info[k]>.39
    assert info['zones']['transition']['lower_at_sampled_sections']>.43
    assert .044<info['worst_abs_xi']<.088
