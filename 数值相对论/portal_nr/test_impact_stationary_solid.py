"""Massive periodic boundary nodes and mechanics on an uncut collar."""
import json
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from . import impact_stationary_solid as ss,impact_stationary_flow as flow
    from . import impact_stationary_envelope as contact
    from . import impact_stationary as st,impact_bridge_exterior as ex
else:
    import impact_stationary_solid as ss,impact_stationary_flow as flow
    import impact_stationary_envelope as contact
    import impact_stationary as st,impact_bridge_exterior as ex


@pytest.fixture(scope='module')
def solid():
    g=ss.bg.Collar(ss.bg.bridge.Rim(slicing=ss.clock()),n=10,nz=48,guard=14,s=0.)
    return ss.Solid(g,flow.Frame(g,0.),grading=.5)


def test_cold_anchor_and_corner_inertia(solid):
    m=solid
    a=m.pair.a
    assert m.n==11 and m.xyz.shape==(11,11,48,3)
    assert m.nodes[0]==-a and m.nodes[-1]==a
    assert m.widths.sum()==pytest.approx(2.*a)
    assert np.min(m.vol)>0. and np.min(m.w)>0.
    assert np.min(3.*m.w[...,None]-abs(m.coeff))>0.
    assert m.handoff_error<1.e-12
    assert not m.state0.heat.any()
    # Each circumference point appears once. The two endpoint hats
    # on each open material axis have exactly a half-cell weight.
    np.testing.assert_array_equal(m.xyz[0,0,:,2],np.arange(m.nz)*m.dx)
    assert m.widths[0]==pytest.approx(.5*(m.nodes[1]-m.nodes[0]))
    assert m.widths[-1]==pytest.approx(.5*(m.nodes[-1]-m.nodes[-2]))
    assert m.pitch[0,0,0,0]<m.pitch[m.n//2,0,0,0]
    stage=m.evaluate(m.state0,lambda t,x:m.frame.spatial(0,x))
    np.testing.assert_allclose(stage.velocity,np.broadcast_to(m.bias,stage.velocity.shape),atol=2.e-14)
    np.testing.assert_array_equal(stage.stress,m.cold)
    J,H=m.frame.jet(0,m.xyz)
    # Independent finite difference at constant old spatial labels. A
    # change of the time gradient through the opposite disk changes p
    # even though the incoming material has zero coordinate velocity.
    f=m.frame
    points=m.xyz.reshape(-1,3)
    mask=f._mask(0,0.,points)
    def momentum(h):
        g=f._reference(0,h,points,False,mask)[0].reshape(m.g0.shape)
        return ss.mat.evaluate(g,m.Q0,np.zeros_like(m.p0),m.w,m.coeff,m.sign).p
    h=5.e-6
    rate=(8.*(momentum(h)-momentum(-h))-(momentum(2*h)-momentum(-2*h)))/(12.*h)
    assert abs(rate).max()>1.
    predicted=np.einsum('...ji,...j->...i',H[...,1:,0,1:],m.p0)+rate
    np.testing.assert_allclose(stage.force,predicted,atol=2.e-8,rtol=1.e-10)
    _,_,_,T=f.anchor(0,m.xyz)
    jac=np.sqrt(-np.linalg.det(m.g0))*np.linalg.det(m.Q0)
    density=m.cold.sum(axis=0)/(m.vol*jac)[...,None,None]
    np.testing.assert_allclose(m.g0@density@m.g0,T,atol=2.e-11)
    assert stage.report['min_clock']>0. and stage.report['min_det']>0.
    new,report=m.wave(m.state0,stage.g,stage.Q,1.e-6,length=.0004)
    assert report['heat_added']==[0.,0.]
    assert not new.heat.any()
    np.testing.assert_array_equal(new.P,m.state0.P)


def test_reference_volume_and_mass_do_not_depend_on_grading(solid):
    m=solid
    pi=np.pi
    L=pi/2
    V=m.rim.h**2*(pi*(pi*L-2.)+2.*(pi*L**2-4.*L+pi/2.)/m.rim.D)
    assert m.vol.sum()==pytest.approx(V*2.*pi*m.pair.R,rel=2.e-15)
    M=np.sum(m.vol*m.w)
    for n,grade in ((5,0.),(10,.5),(19,1.)):
        axis=ss._axis(m.pair.a,n,grade)[0]
        measure,mass=ss._lump(axis,m.rim)
        assert np.min(measure)>0. and np.min(mass)>0.
        np.testing.assert_array_equal(measure,measure[::-1,::-1])
        np.testing.assert_array_equal(mass,mass[::-1,::-1])
        assert measure.sum()==pytest.approx(V,rel=2.e-15)
        assert np.sum(measure*mass)*2.*pi*m.pair.R==pytest.approx(M,rel=5.e-14)


def test_adjoint_including_periodic_seam(solid):
    m=solid
    rng=np.random.default_rng(7143)
    D=rng.normal(size=m.state0.X.shape)
    A=rng.normal(size=D.shape+(3,))
    lhs=np.sum(m.vol[...,None,None]*A*m.gradient(D))
    rhs=np.sum(m.vol[...,None]*D*m.elastic(A))
    assert lhs==pytest.approx(rhs,abs=2.e-13)
    np.testing.assert_allclose(np.sum(m.vol[...,None]*m.elastic(A),axis=(1,2,3)),0.,atol=3.e-13)
    # A full winding transports the same labels. No branch-cut jump in Q.
    x=m.state0.X.copy()
    x[...,2]+=2.*m.length
    np.testing.assert_allclose(m.positions(x),m.state0.X,atol=2.e-14)
    Q=m.deformation(x)[0]
    np.testing.assert_allclose(Q,np.broadcast_to(m.Q0,Q.shape),atol=4.e-14)
    x[...,0]*=-1.
    with pytest.raises(ArithmeticError,match='folded'):m.deformation(x)


def test_reflection_sbp_and_no_extra_null_modes(solid):
    m=solid
    for n in (8,9,11):
        u,w,_,D=ss._axis(m.pair.a,n,.55)
        A=w[:,None]*D
        boundary=np.zeros_like(D)
        boundary[0,0],boundary[-1,-1]=-1.,1.
        np.testing.assert_allclose(A+A.T,boundary,atol=2.e-15)
        np.testing.assert_allclose(D,-D[::-1,::-1],atol=2.e-15)
        np.testing.assert_allclose(D@u,1.,atol=2.e-15)
        assert np.linalg.matrix_rank(D)==n-1
    azimuth=ss.bg._angular(np.eye(m.nz)[None,None])[0,0]
    assert np.linalg.matrix_rank(azimuth)==m.nz-1
    assert np.linalg.norm(azimuth@((-1.)**np.arange(m.nz)))>1.


def test_trilinear_motion_bound_and_hidden_fold(solid):
    m=solid
    x=m.state0.X.copy()
    v=np.zeros_like(x)
    v[...,0]=-32.*x[...,0]
    info=m.cell_rates(x,v)
    assert info['cell_certified']
    assert info['cell_volume_lower']==1. and info['cell_corner_ratio']==1.
    assert info['cell_rate']==pytest.approx(32.)
    assert m.cell_rates(x+v/64.,v)['cell_rate']==pytest.approx(64.)
    # A single edge changes sign. The nodal derivative still mixes in
    # enough of the next label to pass its local positivity test.
    i=m.n//2
    x[:,i:,...,0]-=1.1*(m.nodes[i]-m.nodes[i-1])
    assert m.deformation(x)[2]>0.
    with pytest.raises(ArithmeticError,match='trilinear'):m.cell_rates(x,v)


def test_variational_force_and_periodic_heating(solid):
    m=solid
    rng=np.random.default_rng(45)
    def sample(t,x):
        G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(len(x),4,4)).copy()
        d=np.zeros((len(x),4,4,4))
        G[:,0,0]+=.01*t-.03*x[:,0]
        d[:,0,0,0]=.01
        d[:,1,0,0]=-.03
        return G,d
    s=m.state0
    X=s.X+1.e-5*rng.normal(size=s.X.shape)
    P=s.P+.02*rng.normal(size=s.P.shape)
    e=s.heat+.0002
    base=m.evaluate(ss.State(X,P,e),sample)
    dX=rng.normal(size=X.shape)*.01
    dP=rng.normal(size=P.shape)*.12
    dot=ss.mat._dot
    work=ss._sum(m.vol*(dot(dP,base.velocity)-dot(dX,base.force)))+base.report['metric_power']
    def energy(h):
        a=m.evaluate(ss.State(X+h*dX,P+h*dP,e),sample,h)
        return np.asarray(a.report['energy'])
    h=1.e-5
    np.testing.assert_allclose((energy(h)-energy(-h))/(2.*h),work,atol=2.e-9,rtol=2.e-7)
    wires=[]
    s1,r=m.wave(ss.State(X,P,e),base.g,base.Q,1.e-6,length=.0004,
                flux=lambda x,y,J:wires.append(y-x))
    assert min(r['heat_added'])>0.
    assert max(r['momentum_error'],r['energy_error'])<1.e-13
    assert max(abs(d[...,2]).max() for d in wires)<2.*m.dx
    assert np.min(s1.heat-e)>=0.
    json.dumps(r,allow_nan=False)


def test_both_contacts_have_correct_absolute_energy(solid):
    m=solid
    sample=lambda t,x:m.frame.spatial(0,x)
    initial=m.evaluate(m.state0,sample)
    dt=1.e-6
    after,checks,_=contact.drift(m,.5*dt,m.state0,initial.g,initial.Q,
                                 initial.velocity,m.surface)
    _,p,e=after
    v,a=ss.mat.canonical(initial.g,initial.Q,p,m.w,m.coeff,m.sign,heat=e)
    dH=m.vol*(ss.mat._dot(v,p)-a.L-initial.H)
    # Check actual canonical momentum after converting from each contact
    # chart and back. A signed sum alone can hide a bad transform because
    # positive and negative phases initially cancel to roundoff.
    for j,r in enumerate(checks):
        assert set(r['chart'])=={'central','outer'}
        assert r['gap']>=-1.e-12
        assert np.sum(m.vol*e[j])>0.
        assert abs(dH[j].sum())<1.e-14
        expected=np.zeros(dH[j].size)
        np.add.at(expected,r['events'][:,:4].astype(int),r['event_work']*m.pair.h**2)
        np.testing.assert_allclose(dH[j].ravel(),expected,atol=1.e-14)
    assert not m.state0.heat.any()
    np.testing.assert_array_equal(m.state0.P,m.p0)
    state=m.state0
    memory=None
    moments=[]
    for i in range(2):
        state,_,memory,report=m.advance(state,sample,i*dt,dt,memory=memory,
            initial=initial if i==0 else None,
            deposit=lambda t,x,q:moments.append((t,q.stress.shape)))
        assert report['gap']>=-1.e-12
        assert report['error']<1.e-12
        assert min(report['heat'])>0.
        np.testing.assert_allclose(report['energy'],initial.report['energy'],
                                   rtol=0.,atol=1.e-11)
        json.dumps(report,allow_nan=False)
    assert moments==[(.5*dt,m.cold.shape),(1.5*dt,m.cold.shape)]


def test_finite_drift_on_both_contact_charts(solid):
    m=solid
    sample=lambda t,x:m.frame.spatial(0,x)
    dt=.0005
    state=m.state0
    memory=None
    for i in range(4):
        state,_,memory,report=m.advance(state,sample,i*dt,dt,memory=memory,heat_rate=12.)
        assert report['gap']>=-1.e-12 and report['error']<1.e-11
        assert report['cell_certified'] and report['cell_volume_lower']>0.
        assert report['cell_rate']<=report['rate']
        assert 0.<report['cfl']<.1 and min(report['heat'])>0.


def test_retimed_parent_on_late_patch_handoff():
    # Exercise the legacy patch path with its own clock, periodic gather
    # and centered Ring masses. No region is cut from the parent here.
    g=ss.bg.Collar(ss.bg.bridge.Rim(slicing=ss.clock()),n=8,nz=24,guard=14,s=.000062)
    f=flow.Frame(g,g.s)
    graph=ex.Exterior(g,ex.central.Disk(g,layers=9)).graph(g.s)
    run=SimpleNamespace(origin=SimpleNamespace(grid=g,children=[]),
        fields=[SimpleNamespace(sample=lambda U,x:f.spatial(0,x))],
        graph=st.sg.freeze(graph),frame=f)
    parent=st.WholeRim(run)
    m=parent.m
    points=m.xyz.reshape(-1,3)
    mask=f._mask(0,f.s0,points)
    def momentum(h):
        G=f._reference(0,f.s0+h,points,False,mask)[0].reshape(m.g0.shape)
        return ss.mat.evaluate(G,m.Q0,np.zeros_like(m.p0),m.w,m.coeff,m.sign).p
    h=5.e-6
    rate=(8.*(momentum(h)-momentum(-h))-(momentum(2*h)-momentum(-2*h)))/(12.*h)
    assert abs(rate).max()>1.
    J,H=f.jet(0,m.xyz)
    predicted=np.einsum('...ji,...j->...i',H[...,1:,0,1:],m.p0)+rate
    states=[a.state[:2] for a in graph.sites]
    borrowed=run.graph.exchange(states)
    rim=(*g.state[2:],np.zeros_like(g.state[2][...,0]))
    v,force,_=parent.rhs(states,borrowed,rim,[])[0]
    np.testing.assert_allclose(force,predicted,atol=2.e-8,rtol=1.e-10)
    np.testing.assert_allclose(v+J[...,1:,0],0.,atol=2.e-14)
