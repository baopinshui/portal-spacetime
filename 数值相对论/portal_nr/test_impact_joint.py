"""Transverse clock, source work, and synchronized pair checks."""
import numpy as np
import pytest
if __package__:
    from . import launch_joint as joint,impact_spatial_review as review
else:
    import launch_joint as joint,impact_spatial_review as review


@pytest.fixture(scope='module')
def pair():
    return joint.initial(layout=(10,48,14,9),until=6.e-5)


def test_same_slice_for_three_impacts(pair):
    g=pair.grid
    a=g.rim.atlas
    assert a.from_external(0.)!=0.
    assert g.rim.lab_clock(0.)==a.pair.contact
    assert pair.mirror
    m=joint.vol.Mosaic(g)
    for c in pair.children:
        m.attach(c)
        assert joint.vol._clock(g.rim,c)==g.s==0.
    assert set(m.regions)=={'disk','outer+','outer-'}
    m.restrict()
    assert (m.remaining>=0.).all()
    assert np.max(np.linalg.inv(g.G)[...,0,0])<0.


def test_ghost_work_is_adjoint(pair):
    e=pair.exterior
    gr=e.graph(pair.grid.s)
    rng=np.random.default_rng(2208)
    work=[]
    for site,active in zip(gr.sites,gr.active):
        U=np.zeros_like(site.state[0])
        U[active]=rng.normal(size=(int(active.sum()),4,4))
        work.append((U,np.zeros_like(U)))
    # Exercise every trilinear and corner arm, also when several
    # receiver points use a common donor in the same chart.
    S=np.zeros_like(pair.grid.G)
    m=gr.targets[0]
    S[m]=rng.normal(size=(int(m.sum()),4,4))
    restricted=gr.exchange(work)[0][0]
    old=(restricted[m]*S[m]).sum()*pair.grid.dx**3
    out=gr.distribute(S)
    assert not out[0][m].any()
    new=0.
    for i,t in out.items():
        assert not t[~gr.active[i]].any()
        new+=(t*work[i][0]).sum()*gr.sites[i].dx**3
    np.testing.assert_allclose(new,old,rtol=3.e-13,atol=1.e-13)


def test_weighted_time_of_impulse(monkeypatch):
    from types import SimpleNamespace
    cs=joint.cs
    G=np.diag([-1.,1.,1.,1.]).reshape(1,1,1,4,4)
    z=np.zeros_like(G)
    disk=SimpleNamespace(G=G,state=(z.copy(),z.copy()),deposit=lambda c,S:S)
    def events(t,b):
        row=np.zeros((1,25))
        row[0,12]=t
        return [dict(events=row,event_forces=np.full((1,4,3),b))]
    c=SimpleNamespace(mesh=SimpleNamespace(normal_inertia=True,tangent=True),
        state=(z,),last_impacts=(events(.1,3.),events(.2,-1.)))
    def flux(c,t,state,dt,*reports):
        x=np.zeros((1,1,1,3,3))
        x[...,0,0]=sum(a['event_forces'][0,0,0] for half in reports for a in half)/dt
        return x
    monkeypatch.setattr(cs.elastic,'impulse_flux',flux)
    cs._impacts(SimpleNamespace(s=.5),c,0.,1.,True,disk)
    u,v=disk.state
    assert v[...,1,1].item()==2.
    assert (u+.5*v)[...,1,1].item()==pytest.approx(3.*.9-.3)


def test_equal_impulse_can_hide_wrong_place_or_time():
    a=np.array([[1.e-5,0.,0.,0.,-1.]])
    b=np.array([[3.e-5,0.,.05,0.,-1.]])
    z=review.compare(a,b,1.e-4)
    assert z['total']==0. and z['cumulative']==pytest.approx(.2)
    assert z['spacetime']==pytest.approx(2.)
    assert review.compare(b,b,1.e-4)['spacetime']==0.
    proj=review.compare(a,b,1.e-4,projections=True)['projections']
    assert proj['x']==pytest.approx(0.,abs=1.e-15)
    assert proj['t']==pytest.approx(2./3.)
    assert proj['y']==pytest.approx(2.)
    assert proj['ty']==pytest.approx(2.)


def test_contact_work_diagnostic_keeps_canceling_phases():
    from types import SimpleNamespace
    audit=review.WorkEvents([0.,0.,0.],(13,13,13),1.)
    e=np.zeros((1,25))
    e[0,4:8]=[-.5,-.5,.5,.5]
    e[0,13:]=6.
    centers=np.full((1,4,3),6.)
    centers[0,:2,0]=5.
    centers[0,2:,0]=7.
    w=np.array([[.5,.5,-.5,-.5]])
    rows=[dict(events=e,same_side=np.array([False]),impulse=0.,
               event_centers=centers,event_work=sign*w) for sign in (1.,-1.)]
    audit(SimpleNamespace(pair=SimpleNamespace(h=1.)),0.,.1,rows,[])
    record=audit.samples[-1]
    assert record['t']==.1 and min(record['phase'])>0.
    assert record['integral']==record['peak']==0.
    np.testing.assert_array_equal(audit.power[0],-audit.power[1])


@pytest.mark.parametrize('central',[True,False])
def test_intermediate_stress_moments(central):
    from types import SimpleNamespace
    zero=np.zeros((2,1,1,4,4))
    c=SimpleNamespace(mesh=SimpleNamespace(tangent=central),
                      t=2.,pair=SimpleNamespace(gamma=1.25),state=(zero,))
    q=joint.cs.Moments(c)
    # The force changes sign. A pure endpoint rule misses the middle
    # pulse entirely, while treating it as centred gives the wrong drift.
    x=zero.copy()
    x[...,1,2]=x[...,2,1]=3.
    x[...,0,3]=x[...,3,0]=1.
    for t,dt,f in ((2.125,.25,2.),(2.5,.5,-1.),(2.875,.25,4.)):
        q.sample(t,dt,f*x,f*x[...,0,:])
    a,b=2.*x,4.*x
    dv,du=q.residual(3.,a,b)
    duration=1./q.rate
    np.testing.assert_allclose(dv+.5*duration*(a+b),duration*x,atol=1.e-15)
    np.testing.assert_allclose(du+duration**2*(a-b)/8.,-.1875*duration**2*x,atol=1.e-15)


def test_plan_expands_clock_plateau():
    s,boxes=joint.patches(.0006,0.,.0003,False,False,.5)
    lo=np.array(boxes[1][3]['origin'])
    assert s.inner>=abs(lo[1])>.36
    assert s.atlas.core>abs(lo[2])
    assert s.profile(lo[1])[0]==0.


def test_reserve_clock_before_loading_larger_windows():
    def make(t,**kw):
        return joint.patches(t,0.,.0003,False,True,.5,.5,**kw)
    short,a=make(.00012)
    wide,b=make(.00012,clock_until=.001)
    last,c=make(.001)
    assert short.inner<wide.inner==last.inner
    assert wide.atlas.core==last.atlas.core
    assert [p[1] for p in a]==[p[1] for p in b]
    assert b[1][1].layers<c[1][1].layers
    with pytest.raises(ValueError,match='reservation'):make(.001,clock_until=.00012)


def test_expanding_nonzero_parent_keeps_old_samples(pair):
    if __package__:from . import impact_joint_expand as expand
    else:import impact_joint_expand as expand
    disk=pair.disk
    U,V=disk.state
    n=pair.children[1]
    # A nonzero incident time derivative located at a new disk point.
    # The old metric and the existing matter are still untouched.
    V[disk.active,1,1]=1.e-12
    try:
        b,d=expand.extend(pair,.00032)
        assert d['sectors'][1]['new_sites']>0
        assert d['sectors'][1]['new_labels']>0
        assert d['total_momentum_error']==0.
        c=b.children[1]
        assert c is not n and c.t==n.t and c.step==n.step
        assert not n.state[1].any()
        assert np.max(c.state[1])==pytest.approx(1.e-12,abs=1.e-24)
        assert not c.state[2].any() and not c.state[3].any()
    finally:
        V[disk.active,1,1]=0.
