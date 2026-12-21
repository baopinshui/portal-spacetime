"""Independent clock, pairing, overlap and stress checks for throat incidence."""
import json
import numpy as np
import pytest

if __package__:
    from . import impact_throat as throat
else:
    import impact_throat as throat


PAIRS=(throat.Pair(),throat.Pair(R=1.6,a=.2,b=1.6,d=3.4,v=.26))


def test_default_pairing_clock_and_serialization():
    p=PAIRS[0]
    q=throat.from_pair(p)
    assert q==throat.Throat()==throat.Throat.from_pair(p)
    assert isinstance(q,throat.Pair) and q.b==2*q.R and q.v==.8
    assert throat.Throat(**json.loads(json.dumps(q.to_dict(),allow_nan=False)))==q
    assert throat.to_dict(q)==q.to_dict()
    # Transform the two original incident faces into the receiver rest
    # axes. Each reaches the shared cut at the same proper clock.
    T=(p.d-p.a/p.gamma)/(2.*p.v)
    np.testing.assert_allclose(q.contact,T/p.gamma,atol=2.e-15,rtol=0.)
    first=p.contact/p.gamma-p.v*p.a
    np.testing.assert_allclose(q.contact-first,p.a/q.v,atol=1.e-15,rtol=0.)
    np.testing.assert_allclose(q.center_time,p.center_time/p.gamma,atol=1.e-15,rtol=0.)
    L=q.rim_events(q.contact)
    assert L.shape==(2,1,3) and np.all(L==0.)
    assert p.a/q.v/(1.-p.v)<np.sqrt(p.R**2-(.5*p.b)**2)
    for side in (-1,1):
        lab=throat.lab_image(p,0.,[0.,0.,0.],side)
        expected=[T,-side*p.b/2,0.,side*(p.d/2-p.v*T-p.a/p.gamma)]
        np.testing.assert_allclose(lab,expected,atol=2.e-15,rtol=0.)
        labels,_,mask=throat.frame(q,0.,[0.,0.,0.],side)
        assert mask
        np.testing.assert_allclose(labels,[side*p.a,-np.pi/2,np.pi if side>0 else 0.])
    # The local tangent problem is separate from the old b<2R solver.
    with pytest.raises(ValueError):
        throat.Pair(**q.to_dict())
    with pytest.raises(ValueError,match='b=R'):
        throat.from_pair(throat.Pair(b=1.99))


@pytest.mark.parametrize('p',PAIRS)
def test_same_local_event_despite_different_affine_clocks(p):
    q=throat.from_pair(p)
    xyz=np.array([[.01,-.02,.04],[.03,.025,-.035],[0.,0.,0.]])
    t=np.array([-.006,-.003,0.])
    lab=[]
    for side in (-1,1):
        event=throat.lab_image(p,t,xyz,side)
        lab.append(event)
        offset=np.array([0.,-side*p.b/2,0.,-side*p.d/2])
        original=(event-offset)@p.boost(side).T
        np.testing.assert_allclose(original,np.column_stack((t+q.contact,xyz)),atol=2.e-15)
        np.testing.assert_allclose(p.boost(-side)@q.boost(side),p.boost(side),atol=2.e-15)
    np.testing.assert_allclose(lab[1][:,0]-lab[0][:,0],2.*p.gamma*p.v*xyz[:,2],atol=1.e-15)
    np.testing.assert_allclose(lab[1][:,1]-lab[0][:,1],-p.b,atol=1.e-15)


@pytest.mark.parametrize('p',PAIRS)
@pytest.mark.parametrize('side',[-1,1])
def test_incident_pullback_of_original_lab_rim(p,side):
    q=throat.from_pair(p)
    # Stay inside the material, away from the discontinuous energy trace.
    radius=p.a*np.array([.07,.04,.16,.24,.18])
    y=p.a*np.array([.22,-.17,.19,-.6,.77])
    t=np.array([-.007,-.003,-.002,0.,.0005])
    depth=p.a*np.array([.15,.08,.12,.05,.21])
    x=side*(p.b-np.sqrt((p.R+radius)**2-y**2))
    z=side*((p.a-np.sqrt(p.a**2-radius**2)+depth)/q.gamma-q.v*t)
    xyz=np.column_stack((x,y,z))
    g,dg,T=throat.cold(q,t,xyz,side)
    labels,E,inside=throat.frame(q,t,xyz,side)
    assert np.all(inside)
    event=throat.lab_image(p,t,xyz,side)
    lab=(p,event[:,0]-p.contact,event[:,1:],side)
    gl,dgl,Tl=throat.geometry.cold(*lab)
    lab_labels,El,mask=throat.geometry.frame(*lab)
    assert np.all(mask)
    A=p.boost(-side)
    metric=A.T@gl@A
    jet=np.einsum('ia,jb,kc,nijk->nabc',A,A,A,dgl)
    source=A.T@Tl@A
    print('v, branch, metric/jet/source errors',p.v,side,np.max(abs(g-metric)),
          np.max(abs(dg-jet)),np.max(abs(T-source)))
    for direct,transformed in ((g,metric),(dg,jet),(T,source),(labels,lab_labels),(E,El@A)):
        np.testing.assert_allclose(direct,transformed,rtol=5.e-12,atol=1.e-12)
    fast,gt,G,vz=throat.reference(q,t,xyz,side)
    np.testing.assert_array_equal(g,fast)
    np.testing.assert_array_equal(T,G)
    np.testing.assert_array_equal(dg[:,0],gt)
    np.testing.assert_allclose(gt,-vz*dg[:,3],atol=1.e-14)
    assert vz==-side*q.v


def test_tangent_onset_and_quarter_power_width():
    q=throat.Throat()
    t=np.array([1.e-8,1.6e-7,1.e-5,1.e-4])
    penetration=q.gamma*q.v*t
    p=np.sqrt(penetration*(2.*q.a-penetration))
    extent=np.sqrt(p*(2.*q.R+p))
    np.testing.assert_allclose(extent[1]/extent[0],2.,rtol=1.e-4)
    for factor in (.95,1.05):
        xyz=np.stack((0.*t,extent*factor,0.*t),axis=-1)
        for side in (-1,1):
            mask=throat.frame(q,t,xyz,side)[2]
            assert np.all(mask==(factor<1.))
            assert not throat.frame(q,-t,xyz,side)[2].any()
    points=np.array([[0.,0.,0.],[.01,.02,-.025],[-.01,-.02,.025]])
    low,high=throat.incident(q,points)
    assert low[3]==q.v and high[3]==-q.v
    np.testing.assert_array_equal(low[0][0],throat.geometry.ETA)
    np.testing.assert_array_equal(high[0][0],throat.geometry.ETA)
    assert np.all(low[2][0]==0.) and np.all(high[2][0]==0.)
    with pytest.raises(ValueError,match='postcontact'):
        throat.incident(q,points,.01)
    with pytest.raises(ValueError,match='host'):
        throat.incident(q,[q.R,0.,0.])
