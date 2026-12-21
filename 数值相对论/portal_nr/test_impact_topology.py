"""Geometry and dynamic data are checked independently of their embedding."""
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from . import impact_topology as topo,launch_joint as joint,impact_bridge_rays as rays
    from . import impact_run_check as rc
    from .test_impact_bridge_volume import incoming
else:
    import impact_topology as topo,launch_joint as joint,impact_bridge_rays as rays
    import impact_run_check as rc
    from test_impact_bridge_volume import incoming


def _compact(t=.00006,reserve=.013,**kw):
    return joint.patches(t,0.,.0003,False,True,.5,.5,heat_length=.0004,
                         clock_until=reserve,compact=True,overlap=True,
                         planning_bytes=16*rc.GiB,**kw)


def test_clock_budget_and_real_tangency():
    a,first=_compact()
    b,last=_compact(.013)
    assert a.parameters()==b.parameters() and a.atlas.core==b.atlas.core
    assert sum(z[-1]['host_bytes'] for z in last)<11*rc.GiB
    assert last[1][1].meridian_floor is not None
    for old,new in zip(first,last):
        assert old[1].normal_prefix==new[1].normal_prefix
        assert np.array_equal(old[1].widths,new[1].widths[:old[1].layers])
    p=last[1][0]
    for t in (.00006,.001,.013):
        y=joint.cs.impact_solver.tangent_screen(p,t)
        d=np.hypot(p.R,y)-p.R
        assert p.a-np.sqrt(p.a**2-d**2)==pytest.approx(t*p.gamma*p.v,abs=2.e-15)
    with pytest.raises(ValueError,match='opposite axial shoulder'):
        _compact(reserve=.018,wide=True)


def test_rolling_boxes_do_not_change_the_time_step(monkeypatch):
    b=SimpleNamespace(grid=SimpleNamespace(s=.000057))
    assert joint.window_end(-.1,.013,.00006,3.e-5)==.00006
    assert joint.window_end(.00006,.013,None,3.e-5)==.013
    assert joint.window_end(.00006,.013,.000001,3.e-5)==pytest.approx(.00009)
    with pytest.raises(ValueError):joint.window_end(.00006,.013,-.1,3.e-5)
    def grow(bundle,goal,ds,cfl):
        assert bundle is b and ds==3.e-5 and cfl==.1
        return b,dict(extension={},contact_host_bytes=0,topology={})
    monkeypatch.setattr(rc,'prepare',grow)
    assert joint.advance_window(b,.00006,.013,1.e-6,.1)==(b,.00006,None)
    _,cap,growth=joint.advance_window(b,.00006,.013,3.e-5,.1)
    assert cap==.00012 and growth['until']==cap and growth['s']==.000057
    assert joint.advance_window(b,.00006,.0001,3.e-5,.1)[1]==.0001


def test_forecast_last_window_from_live_box(monkeypatch):
    clock,boxes=_compact()
    def child(p,m,k,z):
        origin=np.asarray(z['origin'])
        return SimpleNamespace(mesh=m,pair=p,t=.00006*k,origin=origin,config={},
                               xyz=np.broadcast_to(0.,(*z['shape'],3)))
    b=SimpleNamespace(grid=SimpleNamespace(s=.00006,rim=SimpleNamespace(slicing=clock),
                      n=10,nz=48,guard=14),disk=SimpleNamespace(layers=9,radius=1.7),
                      children=[child(*u) for u in boxes],
                      exterior=SimpleNamespace(half=[40,30,13],outer=.54,cut=.45,dx=.099))
    monkeypatch.setattr(rc.expand.enclosure,'live_bounds',lambda c,dt:(c.origin,c.origin))
    calls=[]
    def audit(clock,layout,t,grids,**kw):
        calls.append((layout,t,kw['exterior']['half']))
        return dict(s=t)
    monkeypatch.setattr(rc.joint,'chart_coverage',audit)
    with pytest.raises(ValueError,match='current spacetime chart'):rc.window_plan(b,.45)
    with pytest.raises(ValueError,match='final central grid'):rc.window_plan(b,.018)
    assert not calls
    plan=rc.window_plan(b,.013)
    assert calls==[((10,48,14,9),.013,[40,30,13])]
    assert plan['planned_at']==b.grid.s==.00006
    assert plan['contact_host_bytes']<11*rc.GiB


def test_integrated_clock_is_c3():
    a,_=_compact()
    h=1.e-6
    q=np.array([-.91,-1.15,a.inner,.88,1.1,1.47,a.outer])
    t,d,dd=a.profile(q)
    left,right=a.profile(q-h),a.profile(q+h)
    np.testing.assert_allclose((right[0]-left[0])/(2*h),d,atol=2.e-10)
    np.testing.assert_allclose((right[1]-left[1])/(2*h),dd,atol=3.e-9)
    assert a.profile(0.)[0]==0. and a.profile(2.)[0]==a.s_ext
    assert a.outer_margin>0.


def test_hot_label_pairing_and_transpose():
    clock,boxes=_compact()
    p,m,k,info=boxes[1]
    c=joint.cs.impact_solver.Collision(p,m,compatible=True,bonds=True,commuting=True,
        mixed=True,thermal=True,analytic=True,origin=info['origin'],shape=info['shape'])
    g=joint.cs.bg.Collar(joint.cs.bg.bridge.Rim(slicing=clock),n=10,nz=48,guard=14)
    q=joint.vol.Mosaic(g).attach(c)
    part=q.regions['disk']
    assert 0.<q.audit()['max_fraction']<1.
    rng=np.random.default_rng(47)
    value=rng.normal(size=c.mesh.shape).ravel()
    parent=rng.normal(size=q.vol.shape)
    out=np.zeros_like(q.vol)
    part.deposit(out,value)
    np.testing.assert_allclose(part.sample(np.ones_like(q.vol)),1.,atol=5.e-16,rtol=0.)
    np.testing.assert_allclose((parent*out).sum(),part.sample(parent)@value,rtol=3.e-13)
    np.testing.assert_allclose(value.sum(),out.sum(),rtol=3.e-13)
    u=rng.normal(size=c.state[2].shape)
    load=rng.normal(size=q.parent[1].shape)
    work=np.sum(part.momentum(load)*u.reshape(-1,3))
    target=np.zeros_like(load)
    part.deposit(target,joint.cs.mat._mv(part.dual,u.reshape(2,-1,3)).reshape(-1,3))
    np.testing.assert_allclose(work,(target*load).sum(),rtol=4.e-13)


def test_real_connectivity_and_broken_seam():
    t=.013
    clock,_=_compact()
    g=joint.cs.bg.Collar(joint.cs.bg.bridge.Rim(slicing=clock),n=10,nz=48,guard=14,s=t)
    d=joint.cs.central.Disk(g,layers=9)
    e=joint.ext.Exterior(g,d)
    graph=e.graph(t)
    q=topo.connected(graph)
    assert q['connected_components']==1 and q['overlap_weight_error']<1.e-12
    assert q['disk_sites'][0]==q['disk_sites'][1]>0
    assert q['throat_crossings']==1 and min(q['exterior_returns'])>0
    if __package__:from . import impact_topology_deformation as td
    else:import impact_topology_deformation as td
    probe=td.audit(g,d,e.outward,t)
    assert probe['separate_times']>0 and probe['max_offset']>.01
    assert probe['event']<1.e-12 and probe['acceleration']<1.e-10
    # Remove just the direct return from one bank. The other charts
    # remain connected, but the loop must not be certified from them.
    op=next(t for t in graph.edges[2] if getattr(t,'src',None)==3)
    m=graph.sites[2].xyz[graph.targets[2]][op.dst,2]>0.
    weights=op.w[m].copy()
    op.w[m]=0.
    with pytest.raises(ValueError,match='independent exterior return'):topo.handle(graph)
    op.w[m]=weights
    mid=tuple(n//2 for n in graph.active[1].shape)
    graph.active[1][mid]=False
    with pytest.raises(ValueError,match='glued disk'):topo.seams(graph)
    graph.active[1][mid]=True
    dst=graph.edges[0][0].dst
    dst[1]=dst[0]
    with pytest.raises(ValueError,match='duplicated'):topo.seams(graph)


def test_metric_pivots_and_slicing():
    rng=np.random.default_rng(48)
    J=np.broadcast_to(np.eye(4),(3,4,5,4,4)).copy()
    J[...,1:,1:]+=rng.normal(scale=.2,size=(3,4,5,3,3))
    J[...,1:,0]=rng.normal(size=(3,4,5,3))
    J[...,0,0]=rng.uniform(.2,2.,size=(3,4,5))
    G=J.swapaxes(-2,-1)@np.diag([-1.,1.,1.,1.])@J
    active=np.ones(G.shape[:3],bool)
    base=np.zeros_like(G)
    a,b=topo._metric(base,G,active)
    assert a==pytest.approx((-np.linalg.inv(G)[...,0,0]).min())
    assert b==pytest.approx(np.linalg.det(G[...,1:,1:]).min())
    G[0,0,0,1,1]=-1.
    with pytest.raises(ArithmeticError):topo._metric(base,G,active)
    active[0,0,0]=False
    topo._metric(base,G,active)


def test_ray_nested_boxes_keep_the_same_knot():
    g,c=incoming(True)
    b=SimpleNamespace(grid=g,children=[c],disk=None,exterior=None)
    c.state[0][...,1,1]=1.e-7
    hist=rays.History(b,'central')
    c.t=g.s=g.s+1.e-6
    g.steps+=2
    hist.capture(b)
    old=c.origin.copy()
    offset=np.array([2,1,0])
    c.origin=old-offset*c.mesh.dx
    c.config.update(grid_anchor=old.tolist(),grid_offset=offset.tolist())
    shape=np.array(c.xyz.shape[:3])+2*offset
    c.xyz=c.origin+np.moveaxis(np.indices(shape),0,-1)*c.mesh.dx
    fields=[np.pad(f,[(2,2),(1,1),(0,0),(0,0),(0,0)],mode='edge') for f in c.state[:2]]
    c.state=(*fields,*c.state[2:])
    c.t=g.s=g.s+1.e-6
    g.steps+=2
    hist.capture(b)
    x=np.array([.00031,.002,.00022])
    for a,b in zip(hist.sample(hist.t[1],x,0),hist.sample(hist.t[1],x,1)):
        np.testing.assert_array_equal(a,b)
    with pytest.raises(ValueError):hist.sample(hist.t[1],c.origin,0)
