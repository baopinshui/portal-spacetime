"""Disjoint coverage, across-cut sources, subcell restarts and paired paths."""
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from . import impact_blocks as blocks,impact_gravity as gh,impact_flux as flux,impact_solver as solver
    from . import impact_projection as project,impact_expand as expand
else:
    import impact_blocks as blocks,impact_gravity as gh,impact_flux as flux,impact_solver as solver
    import impact_projection as project,impact_expand as expand


def test_ownership():
    shape=(37,42,33)
    a=np.zeros(shape,dtype=np.int32)
    for b in blocks.blocks(shape,16,179):
        assert a[b.donor].size<=179
        a[b.owned]+=1
    assert np.all(a[1:-1,1:-1,1:-1]==1)
    assert a.sum()==35*40*31


def test_split_nonzero():
    dx=.004
    shape=(9,8,11)
    xyz=dx*(np.moveaxis(np.indices(shape),0,-1)-[4,4,5])
    p=solver.Pair()
    s=SimpleNamespace(mesh=solver.Mesh(dx=dx,tangent=.014),xyz=xyz,pair=p)
    rng=np.random.default_rng(24)
    identity=np.broadcast_to(np.diag([-1.,1.,1.,1.]),shape+(4,4)).copy()
    def sym():
        x=1.e-6*rng.normal(size=identity.shape)
        return x+x.swapaxes(-2,-1)
    A=(identity,np.zeros_like(identity),np.zeros_like(identity),.5)
    B=(*A[:3],-.5)
    g,v,T=identity+sym(),sym(),sym()
    a,r=gh.rhs(g,v,T,dx,A,B,.5/p.h,compact=True)
    b,q=blocks.rhs(s,g,v,T,A,B,max_points=250)
    np.testing.assert_array_equal(a,b)
    assert q==r and np.linalg.norm(b[:,:,5])>0.
    M=1.e-6*rng.normal(size=shape+(4,))
    for spatial in (None,tuple(1.e-4*rng.normal(size=shape+(3,4,4)) for _ in range(2))):
        s.reference_derivatives=spatial
        for a,b in zip(flux.rhs(g,v,T,M,dx,A,B,spatial),blocks.flux(s,g,v,T,M,A,B,max_points=250)):
            np.testing.assert_array_equal(a,b)


def test_trace_restart_and_extension(tmp_path):
    m=solver.Mesh(pitch=.0045,positive=3,negative=2,layers=5,depth=.0004,dx=.004,
                  normal_scheme='sbp',stagger=0.)
    c=solver.Collision(mesh=m,mixed=True,compatible=True)
    rng=np.random.default_rng(17)
    for x in c.state[-2:]:x[:]=rng.normal(size=x.shape)*1.e-11
    c.save(tmp_path/'new.npz')
    d=solver.Collision.load(tmp_path/'new.npz')
    assert len(d.state)==8 and d.config==c.config
    e=expand.grow(d,.00065)
    col=e.mesh.negative-m.negative
    for x,y,z in zip(c.state[-2:],d.state[-2:],e.state[-2:]):
        np.testing.assert_array_equal(x,y)
        np.testing.assert_array_equal(y,z[:,:,:x.shape[2],col:col+x.shape[3]])
        assert np.count_nonzero(z)==np.count_nonzero(x)


def test_double():
    rng=np.random.default_rng(46)
    o=np.zeros(3)
    for _ in range(14):
        x,y=rng.uniform(3.,8.,size=(2,3))
        a,b=rng.normal(size=(2,3))
        w,z=rng.normal(size=2)
        d=np.zeros((13,13,13,3,3))
        q=np.zeros_like(d)
        project.path(d,x,y,a,w,o,1.)
        project.path(d,y,x,b,z,o,1.)
        project.duplex(q,x,y,a,w,b,z,o,1.)
        np.testing.assert_allclose(q,d,atol=7.e-16,rtol=2.e-12)


@pytest.mark.parametrize('scale,power',[(1.,1.),(1.55,.75)])
def test_folded_section_grid_and_cold_extension(scale,power):
    if __package__:
        from . import impact_mesh,impact_throat
    else:
        import impact_mesh,impact_throat
    q=impact_throat.Throat()
    m=solver.Mesh(pitch=.003,positive=3,negative=5,layers=4,depth=.0003,dx=.006,
                  tangent=.010,integrate_weight=True,wall=2,angle=np.deg2rad(8.),
                  radial_scale=scale,radial_power=power)
    s=solver.Collision(q,m,mixed=True,analytic=True)
    v=s.material
    sign=np.array([-1.,1.])[:,None,None,None]
    X,Y,Z=np.moveaxis(v.x,-1,0)
    p=np.hypot(X-sign*q.R,Y)-q.R
    d=q.gamma*sign*Z+np.sqrt(q.a*q.a-p*p)-q.a
    u=np.minimum(d,p/m.slope(q))
    np.testing.assert_allclose(u,np.broadcast_to(v.nodes,p.shape),atol=2.e-14)
    assert (v.vol>0.).all()
    n=np.arange(-m.wall,m.positive+1)
    pm,dm,k=impact_mesh.meridian(m,q,m.pitch*n,0.)
    np.testing.assert_allclose(pm[n>=0],m.radius(n[n>=0]))
    np.testing.assert_allclose(dm[n<0],-m.wall_pitch*n[n<0])
    np.testing.assert_allclose(k[1:-1],np.diff(pm-m.slope(q)*dm)[:-1]/(2*m.pitch)+
                                      np.diff(pm-m.slope(q)*dm)[1:]/(2*m.pitch),rtol=1.e-13)
    B=np.array([[.01,0.,-.02],[.02,.01,0.],[0.,.03,.01]])
    field=np.broadcast_to(v.x@B.T,v.p0.shape)
    face=np.broadcast_to(v.xface@B.T,s.face.shape)
    np.testing.assert_allclose(v.gradient(field,face),np.broadcast_to(B@v.q0,v.p0.shape+(3,)),atol=2.e-12)
    w=expand.grow(s,.00035)
    assert w.mesh.wall>m.wall and w.mesh.negative>m.negative and w.config['analytic']
    i=w.mesh.wall-m.wall
    j=w.mesh.negative-m.negative
    np.testing.assert_array_equal(w.material.x[:,i:i+m.shape[2],j:j+m.shape[3],:m.layers],v.x)
    assert expand.enclosure.certificate(w,.00035)['valid']


def test_work_is_independent_of_evolved_charges():
    if __package__:from . import impact_work as work
    else:import impact_work as work
    rng=np.random.default_rng(567)
    shape=(7,8,9)
    dx=.002
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),shape+(4,4)).copy()
    v=np.zeros_like(g)
    A=(g,v,v,0.)
    c=SimpleNamespace(mesh=solver.Mesh(dx=dx),references=lambda t:(A,A))
    dense=rng.normal(size=g.shape)
    dense+=dense.swapaxes(-1,-2)
    rate=work.mechanical_rate(c,0.,dense,v,v,v[...,0,0])
    expected=sum(-np.gradient(dense[...,0,i+1],dx,axis=i) for i in range(3))
    np.testing.assert_allclose(rate[1:-1,1:-1,1:-1],expected[1:-1,1:-1,1:-1],atol=1.e-12)


def test_work_checkpoint_stationary_and_loaded(tmp_path):
    if __package__:
        from . import impact_work as work
    else:
        import impact_work as work
    m=solver.Mesh(pitch=.005,layers=5,depth=.0005,positive=4,negative=3,dx=.004,
                  normal_scheme='sbp',integrate_weight=True)
    s=solver.Collision(mesh=m,mixed=True,analytic=True,compatible=True,bonds=True,commuting=True)
    w=work.Work(s)
    assert s.report()['velocity']==0.
    s.advance(2.e-5,.2,1.e-5)
    assert s.t>0.
    path=tmp_path/'state.npz'
    s.save(path)
    w.save(path)
    d=solver.Collision.load(path)
    with pytest.raises(ValueError):work.Work(d)
    r=work.Work(d,path)
    for c in (s,d):c.advance(2.e-5,.2,1.e-5)
    for x,y in zip(s.state,d.state):np.testing.assert_array_equal(x,y)
    for k,v in w.arrays().items():np.testing.assert_array_equal(v,r.arrays()[k])
    assert w.report()==r.report() and w.peak['normal_rate']<1.e-9
    assert np.linalg.norm(w.mechanical)>0.

def test_incident_shortcut_only_on_exact_cold_input():
    m=solver.Mesh(pitch=.005,layers=5,depth=.0005,positive=4,negative=3,dx=.004,
                  normal_scheme='sbp',integrate_weight=True)
    c=solver.Collision(mesh=m,mixed=True,analytic=True,compatible=True,bonds=True,
                       commuting=True,t=-4.e-5)
    info=c.advance(0.,dt_max=1.e-5)
    assert info['analytic_incoming'] and c.t==pytest.approx(-3.e-5)
    assert all(not a.any() for a in c.state)
    c.state[1][tuple(n//2 for n in c.xyz.shape[:3])+(2,2)]=1.e-25
    info=c.advance(0.,dt_max=1.e-5)
    assert not info.get('analytic_incoming') and c.state[0].any()
