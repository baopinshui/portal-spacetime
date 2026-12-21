import numpy as np
import pytest
from numpy.testing import assert_allclose
if __package__:
    from . import impact_bridge as b
else:
    import impact_bridge as b


def points():
    return np.stack(np.meshgrid(np.linspace(-.57,.57,55),
            np.linspace(-.59,.59,54),[1.3],indexing='ij'),axis=-1)


def test_full_signed_geometry_and_lab_overlap():
    a=b.Rim()
    X=points()
    q,r,z,mask=a.meridian(X)
    g,d,T,margin=a.reference(X)
    assert np.all(margin>.35)
    assert np.any(mask) and np.any(~mask)
    assert np.all(q[~mask,0]==a.atlas.F0)
    assert np.max(abs(T[~mask]))>1.
    with pytest.raises(ValueError,match='outside lab'):
        a.event(-.35,X[~mask],1)
    for host in (-1,1):
        sel=mask&(host*X[...,0]>0.)&(X[...,1]<0.)
        E,J,H=a.event(-.35,X[sel],host)
        t,Y,I,K=a.inverse(E,host)
        assert_allclose(t,-.35,atol=3.e-15)
        assert_allclose(Y,X[sel],atol=3.e-14)
        assert_allclose(I@J,np.broadcast_to(np.eye(4),J.shape),atol=5.e-14)
        A,D,S=b.inc.cold(a.pair,E[...,0]-a.pair.contact,E[...,1:],host)
        G,P=b.at.pullback(A,D,J,H)
        assert_allclose(G,g[sel],atol=3.e-13)
        assert_allclose(P,d[sel],atol=3.e-11)
        assert_allclose(b.at.tensor(S,J),T[sel],atol=1.e-11)
        I0,K0=b.at.inverse_jet(J,H)
        assert_allclose(K,K0,atol=2.e-11)
        assert np.max(abs(G-b.inc.ETA))>1.


def test_disk_banks_and_seam():
    a=b.Rim()
    X=np.array([[x,y,1.5] for x in (-.26,-.1,0.,.1,.26)
                for y in (-.31,-.35,-.7)])
    E,J,H=a.event(-.45,X,0)
    t,Y,I,K=a.inverse(E,0)
    assert_allclose(t,-.45,atol=1.e-14)
    assert_allclose(Y,X,atol=2.e-14)
    g,d,_,margin=a.reference(X)
    G,D=b.at.pullback(np.broadcast_to(b.inc.ETA,g.shape),np.zeros_like(d),J,H)
    assert_allclose(G,g,atol=2.e-14)
    assert_allclose(D,d,atol=5.e-14)
    assert_allclose(a.atlas.inverse(E)[0],t,atol=2.e-15)
    for host in (-1,1):
        select=host*X[:,0]>=0.
        E0=a.atlas.event(-.45,E[select,1:],host)[0]
        assert_allclose(E0,a.event(-.45,X[select],host)[0],atol=1.e-14)


def test_hessian_tilt_and_core():
    a=b.Rim()
    X=np.array([[-.14,-.26,2.4],[.18,-.135,.3],[.28,-.24,1.1],
                [-.54,.34,1.8],[.34,-.29,2.5],[-.17,.45,3.6],
                [.14,.22,1.2],[.88,.26,1.9]])
    for host in (-1,1):
        x=X[host*X[:,0]>0]
        e,J,H=a.event(-.3,x,host)
        for i,d in enumerate(np.eye(3)):
            h=1.e-5
            A=[a.event(-.3,x+k*h*d,host) for k in (-2,-1,1,2)]
            for k,expected in ((0,J[...,i+1]),(1,H[...,i+1])):
                got=sum(s*a0[k] for s,a0 in zip((1,-8,8,-1),A))/(12.*h)
                assert_allclose(got,expected,atol=1.e-8,rtol=1.e-8)
    core=np.array([[0.,0.,0.],[0.,-.29,1.2],[-.002,-.29,.9]])
    G,d,T,m=a.reference(core)
    assert np.all(m==1.) and np.all(np.isfinite(d))
    assert np.all(np.linalg.det(G)<0.) and np.min(abs(T[:,0,0]))>0.


def test_both_sides_of_inward_rim():
    a=b.Rim()
    x=np.array([[.25,-a.pair.a,0.],[-.1,-a.pair.a,.2]])
    for k in (1.,-1.):
        p=a.reference(x+[0.,k*1.e-9,0.])
        q=a.reference(x)
        for f,g in zip(p[:2],q[:2]):
            assert_allclose(f,g,atol=2.e-6)
