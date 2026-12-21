"""Regressions for the moving inner cut at simultaneous contact."""
import numpy as np
import pytest
from numpy.testing import assert_allclose
if __package__:
    from . import impact_bridge_exterior as ex,impact_bridge_slicing as sl
    from . import impact_bridge_exterior_inset as inset
else:
    import impact_bridge_exterior as ex,impact_bridge_slicing as sl
    import impact_bridge_exterior_inset as inset


@pytest.fixture(scope='module')
def graph():
    r=ex.bg.bridge.Rim(slicing=sl.Slicing(sl.at.Atlas(core=.042,shoulder=.060)))
    g=ex.bg.Collar(r,n=10,nz=48,guard=14,s=0.)
    d=ex.central.Disk(g,layers=9)
    e=ex.Exterior(g,d)
    return e.graph(g.s)


def test_actual_label_event_and_first_jet(graph):
    g=graph.e.grid
    r=g.rim
    x=g.xyz[graph.deep]
    assert len(x)>0 and graph.clock.mask.any()
    P,J,H,shift,C,D=inset.jets(g,graph.s,x)
    assert shift.min()<-.03
    assert (C[:,0,0]>0.).all()
    # Independent analytic cold branch of the opposite disk.
    E,K,L=r.slicing.disk_event(graph.s,P)
    G,dg,T=g.reference(x)
    h,u=ex.bg.at.pullback(G,dg,C,D)
    for sign in (-1,1):
        m=np.sign(x[:,0])==sign
        y=E[m]
        a,b,_=ex.bg.inc.cold(r.atlas.throat,y[:,0]-r.atlas.throat.contact,y[:,1:],sign)
        v,w=ex.bg.at.pullback(a,b,K[m],L[m])
        z,j=ex.bg.at.pullback(v,w,J[m],H[m])
        assert_allclose(z,h[m],atol=1.e-13)
        assert_allclose(j,u[m],atol=2.e-11)


def test_corner_and_deep_virtual_work(graph):
    g=graph.e.grid
    rng=np.random.default_rng(137)
    pairs=tuple((rng.normal(size=t.G.shape),np.zeros_like(t.G)) for t in graph.sites)
    U=graph.gather(graph.exchange(pairs)[0][0],pairs)
    for select in (graph.targets[0],graph.deep):
        S=np.zeros_like(U)
        S[select]=rng.normal(size=S[select].shape)
        out=graph.distribute(S)
        a=(U*S).sum()*g.dx**3
        b=sum((pairs[i][0]*y).sum()*graph.sites[i].dx**3 for i,y in out.items())
        assert abs(a)>1.e-8
        assert_allclose(a,b,atol=1.e-13,rtol=1.e-12)
    assert np.count_nonzero(out[1])>0


def test_tilted_plateaux_equal_direct_map(graph):
    e=graph.e
    x=e.xyz
    ref=ex.mapping.reference(e.grid.rim,graph.s,x[...,2].ravel(),
                             x[...,1].ravel(),x[...,0].ravel())
    for a,b in zip(ref,e.reference(graph.s)):
        np.testing.assert_array_equal(a.reshape(b.shape),b)


def test_crossing_cold_interval(graph):
    e=graph.e
    j=e.joined(e.grid,e.disk)
    row=j.advance(.0006)
    assert row['s']==.0006
    assert all(not a.any() for a in j.state)


def test_original_clock_uses_no_extra_matter_source():
    r=ex.bg.bridge.Rim(slicing=sl.Slicing())
    g=ex.bg.Collar(r,n=8,nz=32,guard=12,s=-2.e-5/r.pair.gamma)
    d=ex.central.Disk(g,layers=7)
    j=ex.Exterior(g,d).joined(g,d)
    fields=j.graph.exchange(ex._pairs(j.state))
    u=j.graph.gather(fields[0][0],ex._pairs(j.state))
    S,v,F,_=g.ring.evaluate(u,*g.state[2:],j.graph.clock)
    assert not S.any() and not v.any() and not F.any()


def test_same_disk_node_has_two_correct_bank_traces(graph):
    r=graph.e.grid.rim
    p=r.pair
    pts=np.array([[.28,.2,0.],[-.12,.78,0.]])
    for d in graph.sites[1:3]:
        E,J,_=ex.central._face_event(r,pts,d.outward)
        for flip in (False,True):
            host=(1 if d.outward else -1)*(-1 if flip else 1)
            Y,B,_=ex.mapping.disk(d,0.,pts,opposite_trace=flip)
            L,I,_=r.slicing.lab_event(0.,Y)
            expected=E@p.boost(host).T+np.array([0.,host*p.b*.5,0.,host*p.d*.5])
            assert_allclose(L,expected,atol=3.e-14)
            assert_allclose(I@B,p.boost(host)@J,atol=3.e-14)


def test_retimed_gh_halo(graph):
    e=graph.e
    g=e.grid
    s=.04
    stage=ex.exchange.Graph(e,s)
    mask=stage.retimed
    assert mask.any() and not (stage.active[0]&mask).any()
    moved,dt=stage.clock.stage(g,np.zeros_like(g.G))
    eps=1.e-7
    def cold(t):
        C=inset.jets(g,t,g.xyz[mask])[4]
        return ex.bg.at.tensor(g.G[mask],C)
    assert_allclose(moved.G[mask],cold(s),atol=3.e-14)
    assert_allclose(dt[mask],(cold(s+eps)-cold(s-eps))/(2.*eps),
                    atol=3.e-7,rtol=1.e-7)
    assert not g.ref[1].any()
    pairs=tuple((np.zeros_like(t.G),np.zeros_like(t.G)) for t in stage.sites)
    for U,V in pairs:U[...,0,0]=1.
    field,rate=stage.exchange(pairs)[0]
    assert np.isfinite(rate[mask]).all()
    assert_allclose(field[mask][:,0,0],1.,atol=3.e-13)


def test_bent_throat_corner_and_derivative(graph):
    if __package__:from . import impact_bridge_exterior_corner as corner
    else:import impact_bridge_exterior_corner as corner
    # An actual loss of support with straight w segments. The query
    # lies less than a millimetre from the moving inner face.
    s=.07
    a=ex.exchange.Graph(graph.e,s)
    r=graph.e.grid.rim
    P=np.array([[.89964471,.50900827,.08684323]])
    W=ex.mapping.W(r,s,P[:,1])
    assert 0.<W[0]-P[0,2]<.001
    C=np.eye(4)[None]
    op=corner.Corner(a,P,C,np.array([0]))
    x=np.zeros((op.size,3))
    speed=np.zeros(op.size)
    for k,j,idx,B in op.readers:
        tile=a.sites[k]
        y=tile.xyz.reshape(-1,3)[idx]
        if k==0:
            Z=ex.mapping.collar(tile,s,y@tile.basis[1:,1:])[0]
        elif k==3:Z=y
        else:
            flip=(y[:,2]==0.)&((B[:,3,0]>0.)!=tile.outward)
            Z=ex.mapping.disk(tile,s,y,opposite_trace=flip)[0]
        x[j]=Z
        speed[j]=np.linalg.inv(B)[:,3,0]
    z=x[:,2]/ex.mapping.W(r,s,x[:,1])
    use=op.lookup[op.w>0.]
    # Both ends are on the same side, so the entire affine segment
    # in zeta avoids both cuts. A donor at the end may be a trace.
    assert np.max(abs(z[use]))<=1.
    assert np.max(z[use])==1. and np.min(z[use])<1.
    q=op.lookup[0]
    assert_allclose(op.w[0]@z[q],P[0,2]/W[0],atol=2.e-13)
    k=r.pair.gamma**2*r.pair.v
    dz=(speed+k*z)/ex.mapping.W(r,s,x[:,1])
    assert_allclose(op.dw[0]@z[q]+op.w[0]@dz[q],k*P[0,2]/W[0]**2,atol=2.e-11)


@pytest.mark.parametrize('s',[.065,.09,.105,.10949])
def test_late_throat_support_is_positive(graph,s):
    a=ex.exchange.Graph(graph.e,s)
    for edges,mask in zip(a.edges+[a.inset],a.targets+(a.deep,)):
        ids=np.concatenate([op.dst for op in edges])
        np.testing.assert_array_equal(np.sort(ids),np.arange(mask.sum()))
        for op in edges:
            assert op.w.min()>=0.
            assert_allclose(op.w.sum(axis=1),1.,atol=1.e-11)


def test_chart_end_rejects_overlapping_clocks(graph):
    with pytest.raises(ValueError,match='shoulders have met'):
        ex.exchange.Graph(graph.e,.10951)
