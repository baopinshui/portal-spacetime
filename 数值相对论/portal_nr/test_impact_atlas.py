"""Independent clock, jet, overlap, matter and history checks."""
from types import SimpleNamespace
import numpy as np
from numpy.testing import assert_allclose
import pytest
if __package__:
    from . import impact_atlas as atlas, impact_geometry as geo, impact_material as mat
else:
    import impact_atlas as atlas, impact_geometry as geo, impact_material as mat


def test_clock_and_differential():
    a=atlas.Atlas()
    p=a.pair
    for m in (-1,1):
        z=np.linspace(.004,.55,77)*(-m)
        xyz=np.column_stack((z*.1,1.3+z*.2,z))
        s=-.04
        e,J,H=a.event(s,xyz,m)
        u,r=a.inverse(e,m)
        assert_allclose(u,s,atol=2e-15)
        assert_allclose(r,xyz,atol=2e-15)
        assert np.all(np.linalg.inv(atlas.tensor(geo.ETA,J))[:,0,0]<0.)
        out=abs(z)>=a.shoulder
        assert np.all(e[out,0]==a.clock(s)) and np.all(J[out,0,3]==0.)
        assert np.all(a.owners(xyz[out])==m)
        assert_allclose(a.central(s,z[abs(z)<a.core]),s,atol=1e-16)
        assert_allclose(a.from_external(a.external(s)),s,atol=2e-15)
        assert_allclose(a.from_central(a.central(s,z),z),s,atol=2e-15)
        for i in range(4):
            h=1.e-5
            v=np.eye(4)[i]*h
            samples=[a.event(s+j*v[0],xyz+j*v[1:],m) for j in (-2,-1,1,2)]
            for f,truth in enumerate((J[...,i],H[...,i])):
                test=sum(w*sample[f] for w,sample in zip((1,-8,8,-1),samples))/(12*h)
                assert_allclose(test,truth,atol=1e-9)
        with pytest.raises(ValueError,match='wrong exterior'):
            a.event(s,xyz,-m)
    assert_allclose(a.event(0.,[0.,0.,0.])[0][0],a.throat.contact)
    assert a.clock(0.)>p.contact
    with pytest.raises(ValueError,match='curved rim'):
        a.event(.01,[p.R,0.,.01])


def test_recover_nondefault_clock():
    a=atlas.Atlas(atlas.Pair(R=2.3,b=2.3,d=5.5,v=.37))
    b=atlas.Atlas.from_throat(a.throat)
    assert b.throat==a.throat
    assert_allclose([b.pair.v,b.pair.d,b.at_contact],
                    [a.pair.v,a.pair.d,a.at_contact],atol=2e-15)


@pytest.mark.parametrize('side',[-1,1])
def test_same_physical_branch_both_charts(side):
    a=atlas.Atlas()
    m=-side
    xi=side*np.array([.052,.087,.115,.166,.204])
    xyz=np.column_stack((-.03*side+xi*.05,xi*.2,xi))
    s=-.003
    q,Jq,Hq=a.event(s,xyz)
    p,Jp,Hp=a.event(s,xyz,m)
    lab,E,mask=a.labels(s,xyz,side)
    lab2,E2,mask2=geo.frame(a.pair,p[:,0]-a.pair.contact,p[:,1:],side)
    assert mask.all() and np.array_equal(mask,mask2)
    assert_allclose(lab,lab2,atol=2e-14)
    assert_allclose(E,E2@Jp,atol=2.e-13)
    def incident(pair,e,J,H):
        g,dg,T=geo.cold(pair,e[:,0]-pair.contact,e[:,1:],side)
        return (*atlas.pullback(g,dg,J,H),atlas.tensor(T,J))
    left=incident(a.pair,p,Jp,Hp)
    right=incident(a.throat,q,Jq,Hq)
    for l,r in zip(left,right):
        assert_allclose(l,r,rtol=3e-12,atol=3e-12)
    g,dg=atlas.pullback(*left[:2],*atlas.inverse_jet(Jp,Hp))
    truth=geo.cold(a.pair,p[:,0]-a.pair.contact,p[:,1:],side)
    assert_allclose(g,truth[0],atol=2e-14)
    assert_allclose(dg,truth[1],atol=1e-13)


def test_stressed_material_jet_reslicing():
    a=atlas.Atlas()
    n=9
    z=np.linspace(.02,.25,n)
    _,J,_=a.event(-.08,np.column_stack((z*0,z*4,z)),-1)
    rng=np.random.default_rng(833)
    F=np.eye(4)+.04*rng.normal(size=(n,4,4))
    g=atlas.tensor(geo.ETA,F)
    Q=np.eye(3)+.08*rng.normal(size=(n,3,3))
    Q[1::2,:,2]*=-1.
    v=.12*rng.normal(size=(n,3))
    w=rng.uniform(.1,.8,n)
    c=w[:,None]*rng.uniform(-1.,1.,size=(n,3))
    phase=np.where(np.arange(n)%3,1.,-1.)
    G,U,V,P=atlas.route_material(g,Q,v,w,c,phase,J)
    assert_allclose(mat.velocity(G,U,P,w,c,phase),V,atol=3e-14)
    def stress(g,Q,v):
        a=mat.evaluate(g,Q,v,w,c,phase)
        scale=np.abs(np.linalg.det(Q))*np.sqrt(-np.linalg.det(g))
        return 2.*(g@a.dg@g)/scale[:,None,None]
    assert_allclose(stress(G,U,V),atlas.tensor(stress(g,Q,v),J),atol=3e-13)
    g1,Q1,v1,p1=atlas.route_material(G,U,V,w,c,phase,np.linalg.inv(J))
    for left,right in zip((g1,Q1,v1,p1),(g,Q,v,mat.evaluate(g,Q,v,w,c,phase).p)):
        assert_allclose(left,right,atol=2e-13)


def test_history_analytic_jet_and_one_sided_continuity():
    a=atlas.Atlas()
    p=a.pair
    xyz=np.array([[.008,1.39,.214],[.004,1.35,.232],[.013,1.41,.267]])
    s=np.array([-.052,-.046,-.041])
    e,J,H=a.event(s,xyz,-1)
    dx=.025
    origin=e[0,1:]-6*dx
    grid=origin+dx*np.moveaxis(np.indices((13,13,13)),0,-1)
    A=np.arange(16.).reshape(4,4)
    A=(A.T+A)*3.e-4
    def field(t,x):
        z=t-.1+(x-origin)@np.array([1.,-.4,.6])
        return z[...,None,None]**3*A,3.*z[...,None,None]**2*A
    c=SimpleNamespace(pair=p,mesh=SimpleNamespace(dx=dx),origin=origin)
    c.t=float(a.external(s[0]))
    c.state=field(c.t,grid)
    history=atlas.History(c)
    c.state[0].fill(0.)
    with pytest.raises(ValueError,match='extrapolation'):
        history.sample(e)
    c.t=float(a.external(s[-1]))
    c.state=field(c.t,grid)
    history.capture(c)
    g,dg=history.sample(e)
    target,d=field(e[:,0]-p.contact,e[:,1:])
    jet=np.einsum('i,nab->niab',[1.,1.,-.4,.6],d)
    assert_allclose(g,target+geo.ETA,atol=2e-15)
    assert_allclose(dg,jet,atol=3e-14)
    u,du=a.read(history,s,xyz,-1,residual=True)
    g0,dg0=atlas.pullback(target,jet,J,H)
    assert_allclose(u,g0,atol=2e-15)
    assert_allclose(du,dg0,atol=3e-14)
    with pytest.raises(ValueError,match='halo'):
        history.sample(e+[0.,.4,0.,0.])


def test_null_crossing_and_nonaffine_shoulder():
    a=atlas.Atlas()
    p=a.pair
    z=np.linspace(-.25,.25,201)
    xyz=np.column_stack((z*0,z*0+1.5,z))
    # A null geodesic travelling +xi. The visible lab image changes at
    # the throat cut, including a physical Doppler shift.
    s=a.from_central(z-.15,z)
    assert np.all(np.diff(a.clock(s))>0.)
    _,J,H=a.event(s,xyz)
    I,K=atlas.inverse_jet(J,H)
    k=np.array([1.,0.,0.,1.])
    v,b=atlas.curve_jet(k,np.zeros(4),I,K)
    g,dg=atlas.pullback(geo.ETA,np.zeros((4,4,4)),J,H)
    assert_allclose(np.einsum('ni,nij,nj->n',v,g,v),0.,atol=2e-15)
    assert_allclose(atlas.geodesic_acceleration(g,dg,v),b,atol=2e-14)
    assert np.max(abs(b))>1.
    middle=100
    t1=a.event(s[middle],xyz[middle],1)[0]
    t2=a.event(s[middle],xyz[middle],-1)[0]
    photon=p.boost(1)@k
    event,vector=a.crossing(t1,photon,1)
    assert_allclose(event,t2,atol=2.e-15)
    assert_allclose(t1[0],event[0],atol=1.e-15)
    assert_allclose(vector,p.boost(-1)@k,atol=1.e-15)
    assert_allclose(vector[0]/photon[0],(1.+p.v)/(1.-p.v))
    with pytest.raises(ValueError,match='disk cut'):
        a.crossing(a.event(s[0],xyz[0],1)[0],photon,1)
