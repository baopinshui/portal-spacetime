"""Conservative chart and level transfer with a fixed synthetic atlas."""
from types import SimpleNamespace
import numpy as np
import pytest
if __package__:
    from . import impact_cartesian_sources as cs,impact_cartesian_amr as amr
else:
    import impact_cartesian_sources as cs,impact_cartesian_amr as amr


def _transfer(src,dst,points,active):
    op=cs.sg.FixedTransfer.__new__(cs.sg.FixedTransfer)
    ok,op.idx,op.w,_=cs.sg.ex._nodes(points,active,False)
    assert ok.all()
    op.src=src
    op.dst=np.asarray(dst)
    op.J=np.broadcast_to(np.eye(4),(len(points),4,4)).copy()
    op.J[:,1:,1:]=[[1.2,.3,2.2],[.2,.9,-.4],[-.1,.3,.8]]
    return op


def _example(count=0,order=1):
    graph=cs.sg.ex.Graph.__new__(cs.sg.ex.Graph)
    fields=[]
    for i,h in enumerate((.8,.4,.4,.6)):
        shape=(11,11,11)
        origin=np.full(3,-5.*h)
        xyz=origin+h*np.moveaxis(np.indices(shape),0,-1)
        G=np.zeros(shape+(4,4))
        site=SimpleNamespace(dx=h,xyz=xyz,origin=origin,state=(G,G))
        active=np.ones(shape,bool)
        fields.append(SimpleNamespace(site=site,chart=i,active=active,h=h,G=G))
    graph.sites=tuple(f.site for f in fields)
    graph.active=[f.active for f in fields]
    graph.targets=[np.zeros_like(v) for v in graph.active]
    graph.deep=np.zeros_like(graph.active[0])
    k=(slice(1,8),5,5)
    graph.targets[0][k]=True
    graph.deep[8,5,5]=True
    graph.active[0][graph.targets[0]|graph.deep]=False
    points=np.array([[5.,5.,5.],[3.25,4.5,5.2],[5.3,6.2,3.7],[1.1,1.2,1.3]])
    graph.edges=[[],[],[],[]]
    graph.edges[0].append(_transfer(1,np.arange(4),points,graph.active[1]))
    graph.edges[0].append(_transfer(3,[4,5],points[:2],graph.active[3]))
    # A mixed chart corner must keep both original parent readers.
    corner=cs.sg.FixedCorner()
    corner.dst=np.array([6])
    corner.size=2
    corner.lookup=np.array([[0,1]])
    corner.w=np.array([[.25,.75]])
    corner.J=np.eye(4)[None]
    corner.readers=[(src,np.array([r]),np.array([665]),np.eye(4)[None])
                    for r,src in enumerate((1,3))]
    graph.edges[0].append(corner)
    graph.inset=[_transfer(1,[0],points[1:2],graph.active[1])]
    graph.support=lambda x:False
    patches=tuple(amr.Patch(fields[i],(3,3,3),(7,7,7),order=order) for i in (1,3))
    particles=graph if count==1 else cs.cloud.Cloud(graph,count)
    run=SimpleNamespace(fields=fields,graph=graph,particles=particles)
    return run,patches


def _random(fields,patches):
    rng=np.random.default_rng(715)
    coarse=[rng.normal(size=f.G.shape) for f in fields]
    fine=[rng.normal(size=p.shape+(4,4)) for p in patches]
    raw=rng.normal(size=fields[0].G.shape)
    raw[fields[0].active]=0.
    return coarse,fine,raw


@pytest.mark.parametrize('count',[0,1,7])
def test_nested_interpolant_and_composite_load_recover_parent(count):
    run,patches=_example(count)
    s=cs.Sources(run,patches)
    A,_,raw=_random(run.fields,patches)
    B=[p.prolong(A[p.chart]) for p in patches]
    old=cs.Sources(run,())
    np.testing.assert_allclose(s.gather(A,B),old.gather(A,()),rtol=1.e-13,atol=1.e-13)
    C,F=s.distribute(raw)
    target=run.particles.distribute(raw)
    for p,value in zip(patches,F):
        assert np.any(value[p.active]) and not np.any(value[p.halo])
        C[p.chart]+=p.restrict(value)
    for i in target:
        np.testing.assert_allclose(C[i],target[i],rtol=1.e-13,atol=1.e-13)


def test_weak_work_density_and_angular_support():
    run,patches=_example(order=3)
    s=cs.Sources(run,patches)
    A,B,raw=_random(run.fields,patches)
    C,F=s.distribute(raw)
    lhs=np.sum(s.gather(A,B)*raw)*run.fields[0].h**3
    rhs=sum(run.fields[i].h**3*np.sum(v*A[i]) for i,v in C.items())
    rhs+=sum(p.h**3*np.sum(t*b) for p,t,b in zip(patches,F,B))
    assert lhs==pytest.approx(rhs,rel=3.e-14,abs=3.e-14)
    def integral(c,f):
        v=sum(run.fields[i].h**3*t.sum((0,1,2)) for i,t in c.items())
        return v+sum(p.h**3*t.sum((0,1,2)) for p,t in zip(patches,f))
    np.testing.assert_allclose(integral(C,F),integral(run.particles.distribute(raw),()),
                               rtol=1.e-13,atol=1.e-13)
    full=s.complete(C,F)
    for q,p,v in zip(full,patches,F):
        np.testing.assert_allclose(q,v+p.prolong(C[p.chart]),atol=1.e-14)


def test_mixed_corner_is_unsplit_and_cold_reference_cancels():
    run,patches=_example()
    s=cs.Sources(run,patches)
    raw=np.zeros_like(run.fields[0].G)
    raw[7,5,5]=np.diag([1.,2.,3.,4.])
    coarse,fine=s.distribute(raw)
    assert not any(t.any() for t in fine)
    reference=run.particles.distribute(raw)
    for i in coarse:np.testing.assert_array_equal(coarse[i],reference[i])
    run.cold=raw
    run.solid=SimpleNamespace(positions=lambda x:x)
    run.graph.sites[0].ring=SimpleNamespace(deposit=lambda x,v:v)
    state=(np.zeros((1,3)),)
    stage=SimpleNamespace(stress=raw*run.fields[0].h**3)
    coarse,fine=s.source(state,stage)
    assert not any(t.any() for t in coarse.values()) and not any(t.any() for t in fine)


def test_halo_load_is_inverse_contravariant_density():
    run,patches=_example()
    g=run.graph
    p=patches[0]
    p.requires_halo=True
    q=(2,5,5)
    g.targets[1][q]=True
    g.active[1][q]=False
    op=_transfer(3,[0],np.array([[5.,5.,5.]]),g.active[3])
    g.edges[1].append(op)
    s=cs.Sources(run,(p,))
    a=np.zeros_like(run.fields[3].G)
    a[5,5,5]=np.diag([1.,2.,3.,4.])
    out,=s.complete({3:a},(np.zeros(p.shape+(4,4)),))
    J=op.J[0]
    K=np.linalg.inv(J)
    expected=abs(np.linalg.det(J))*(K@a[5,5,5]@K.T)
    idx=tuple(2*np.array(q)-p.start)
    np.testing.assert_allclose(out[idx],expected,atol=1.e-13)


def test_chart_zero_direct_window_work_gradient_and_cold_subtraction():
    run,_=_example()
    run.s=.2
    f=run.fields[0]
    f.frame=SimpleNamespace(spatial=lambda c,x:(np.zeros((len(x),4,4)),
                                              np.zeros((len(x),3,4,4))))
    for field in run.fields:field.V=np.zeros_like(field.G)
    g=f.site
    g.size=g.nz=11
    g.ring=cs.sg.bg.Ring.__new__(cs.sg.bg.Ring)
    g.ring.c=g
    g.ring.dx=g.dx
    g.ring.origin=g.origin-np.array([0.,0.,2.*g.dx])
    # Support lies strictly inside the active collar away from the seam.
    f.needed=f.active|run.graph.targets[0]|run.graph.deep
    p=amr.Patch(f,(3,1,2),(7,4,5),order=1)
    h,origin,shape=p.h,p.origin,p.shape
    rng=np.random.default_rng(725)
    v0=rng.normal(size=shape+(4,4))
    p._reference=(None,v0,None,None)
    s=cs.Sources(run,[p])
    X=origin+h*np.array([[6.,4.,5.],[2.9,3.7,5.4],[8.9,5.,5.],[1.8,6.,6.]])
    A=rng.normal(size=(len(X),4,4))
    run.solid=SimpleNamespace(state0=SimpleNamespace(X=X),positions=lambda x:x,cold=A)
    run.cold=g.ring.deposit(X,A/g.dx**3)
    C,F=s.source((X,),SimpleNamespace(stress=A),direct=True)
    assert not any(u.any() for u in C.values()) and not F[0].any()
    raw,fine=s.deposit(X,A)
    C,U=s.distribute(raw)
    assert not U[0].any() and not fine[0][p.halo].any()
    np.testing.assert_allclose(raw.sum((0,1,2))*g.dx**3+fine[0].sum((0,1,2))*h**3,
                               A.sum(0),atol=2.e-14)
    fields=[tuple(rng.normal(size=site.G.shape) for _ in range(2)) for site in run.fields]
    child=[tuple(rng.normal(size=shape+(4,4)) for _ in range(2))]
    sample=s.sampler(fields,child,direct=True)
    value,J=sample(run.s,X)
    for k,y in enumerate((value,J[:,0])):
        lhs=np.sum(A*y)
        rhs=sum(run.fields[i].h**3*np.sum(T*fields[i][k]) for i,T in C.items())
        rhs+=h**3*np.sum(fine[0]*(child[0][k]+(v0 if k else 0.)))
        assert lhs==pytest.approx(rhs,rel=2.e-13,abs=2.e-13)
    t=run.s+.035
    eps=2.e-6
    _,grad=sample(t,X)
    for k,d in enumerate(np.eye(3)):
        # At a quadratic B-spline knot the second derivative jumps.
        # Cancel the resulting first-order central difference error.
        def slope(h):return (sample(t,X+h*d)[0]-sample(t,X-h*d)[0])/(2.*h)
        change=2.*slope(eps)-slope(2.*eps)
        np.testing.assert_allclose(change,grad[:,1+k],atol=2.e-9,rtol=5.e-8)
