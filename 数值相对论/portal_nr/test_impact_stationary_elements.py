"""Independent tests for the single-velocity, multi-gradient material."""
import numpy as np
import pytest
if __package__:
    from . import impact_stationary_elements as el,impact_stationary_flow as flow
else:
    import impact_stationary_elements as el,impact_stationary_flow as flow


@pytest.fixture(scope='module')
def m():
    bg=el.base.bg
    g=bg.Collar(bg.bridge.Rim(slicing=el.clock()),n=8,nz=24,guard=14,s=0.)
    return el.Solid(g,flow.Frame(g,0.),n=9,grading=.35)


def test_partition_cold_and_signed_mass(m):
    total=np.zeros_like(m.vol)
    for i,j,_,weight in m.blocks:
        assert np.min(weight)>0.
        total[i,j]+=weight
    np.testing.assert_allclose(total,1.,atol=4.e-16,rtol=0.)
    a=m.evaluate(m.state0,lambda t,x:m.frame.spatial(0,x))
    assert a.report['min_proper_volume']==pytest.approx(1.,abs=2.e-14)
    np.testing.assert_array_equal(a.stress,m.cold)
    np.testing.assert_allclose(a.velocity-m.bias,0.,atol=3.e-14)
    ref=el.mat.mass_terms(a.g,a.Q,m.w,m.coeff,m.sign)
    for x,y in zip(a.mass,ref):
        np.testing.assert_allclose(x,y,atol=2.e-13,rtol=3.e-15)
    after,r=m.wave(m.state0,a.g,a.Q,.0005,12.,length=.0004)
    assert r['heat_added']==[0.,0.]
    np.testing.assert_array_equal(after.P,m.p0)


def test_actual_corner_compression_visible_to_material(m):
    x=m.state0.X.copy()
    i=m.n//2
    pitch=m.nodes[i]-m.nodes[i-1]
    x[:,i:,...,0]-=.97*pitch
    q=m.deformation(x)[0]
    # The corner-to-corner column measures 3% of its initial width.
    # A centered difference blends that with the neighboring full cell.
    assert (np.linalg.det(q)/np.linalg.det(m.Q0)).min()>.4
    e=m.state0.heat
    old=el.mat.mass_terms(m.g0,q,m.w,m.coeff,m.sign,heat=e)
    live=m.mass_terms(x,m.g0,e)
    assert np.min(live.D[:,i,...,0,0]/old.D[:,i,...,0,0])>5.
    x[:,i:,...,0]-=.04*pitch
    with pytest.raises(ArithmeticError,match='corner'):m.corners(x)


def test_all_corner_forces_have_common_hamiltonian(m):
    rng=np.random.default_rng(723)
    s=m.state0
    X=s.X+rng.normal(size=s.X.shape)*.002
    P=s.P+rng.normal(size=s.P.shape)*.1
    e=s.heat+.15
    dX=rng.normal(size=X.shape)*.015
    dP=rng.normal(size=P.shape)*.2
    def sample(t,x):
        g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(len(x),4,4)).copy()
        dg=np.zeros((len(x),4,4,4))
        g[:,0,0]+=.01*t+.025*x[:,1]
        g[:,1,2]=g[:,2,1]=.07
        g[:,0,2]=g[:,2,0]=.06
        dg[:,0,0,0]=.01
        dg[:,2,0,0]=.025
        return g,dg
    def at(dt):return m.evaluate(el.State(X+dt*dX,P+dt*dP,e),sample,dt)
    a=at(0.)
    np.testing.assert_allclose(a.action.p,P,atol=5.e-13,rtol=5.e-13)
    dot=el.mat._dot
    power=el.base._sum(m.vol*(dot(a.velocity,dP)-dot(a.force,dX)))+a.report['metric_power']
    h=1.e-5
    e1,e2=(np.array(at(k).report['energy']) for k in (h,-h))
    np.testing.assert_allclose((e1-e2)/(2*h),power,atol=3.e-9,rtol=3.e-7)
    # Each edge pair is equal and opposite including the last azimuth.
    grad=[rng.normal(size=q.shape) for q in m.corners(X)]
    np.testing.assert_allclose(np.sum(m.vol[...,None]*m.adjoint(grad),axis=(1,2,3)),
                               0.,atol=3.e-13)


def test_contact_and_heat_use_the_same_mass(m):
    sample=lambda t,x:m.frame.spatial(0,x)
    stage=m.evaluate(m.state0,sample)
    dt=.0002
    state,events,mem,r=m.advance(m.state0,sample,0.,dt,initial=stage,heat_rate=12.)
    assert min(r['heat'])>0. and r['cell_certified']
    assert r['error']<1.e-11 and r['gap']>-1.e-12
    assert r['waves']['energy_error']<1.e-13
    final=m.evaluate(state,sample,dt)
    np.testing.assert_allclose(final.report['energy'],r['energy'],rtol=1.e-13,atol=1.e-13)
    # Compare post-contact energy in the frozen metric with the cold
    # phase energy before drift, without re-evaluating the geometry.
    out,checks,_=el.contact.drift(m,dt,m.state0,stage.g,stage.Q,stage.velocity,
                                 m.surface,mass=stage.mass)
    X,P,e=out
    Q=m.corners(m.state0.X)
    mass=m._mass(stage.g,Q,e)
    v,a,_=m._action(stage.g,Q,P,e,mass,False)
    change=el.base._sum(m.vol*(el.mat._dot(v,P)-a.L-stage.H))
    np.testing.assert_allclose(change,0.,atol=2.e-13)
