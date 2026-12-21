"""Contact on a single, closed, periodic material boundary."""
from types import SimpleNamespace
import numpy as np
import pytest
from numpy.testing import assert_allclose

if __package__:
    from . import impact_stationary_envelope as env,impact_stationary_solid as ss
    from . import impact_stationary_flow as flow
else:
    import impact_stationary_envelope as env,impact_stationary_solid as ss
    import impact_stationary_flow as flow


def test_mesh_closed_no_double_corners():
    n,nz=9,24
    ids,F,L=env._mesh(n,nz)
    i,j,k=np.unravel_index(ids,(n,n,nz))
    assert len(np.unique(ids))==len(ids)==4*(n-1)*nz
    assert np.all((i==0)|(j==0)|(i==n-1)|(j==n-1))
    assert np.count_nonzero((k[L]==0).any(1)&(k[L]==nz-1).any(1))==8*(n-1)
    # Every edge has two incident triangles, including the periodic seam.
    sides=np.concatenate([F[:,[a,b]] for a,b in ((0,1),(1,2),(2,0))])
    unique,count=np.unique(np.sort(sides,axis=1),axis=0,return_counts=True)
    assert np.all(count==2)
    assert len(unique)==len(L)
    np.testing.assert_array_equal(unique,np.unique(np.sort(L,axis=1),axis=0))
    # Y reflection and a half turn exchanging the two mouths map the
    # entire triangulation onto itself, not just its set of vertices.
    def faces(points):return set(map(tuple,np.sort(points[F],axis=1)))
    for a,b in ((i,-k),(n-1-i,nz//2-k)):
        mapped=np.ravel_multi_index((a,j,b%nz),(n,n,nz))
        assert faces(ids)==faces(mapped)


def test_certified_corner_faces_are_not_distinct_bodies():
    # An edge on the cap and a triangle on its incident side can have
    # crossing *chords* although the trilinear element is regular.
    ids,_,_=env._mesh(9,24)
    links=env._corner_links(9,24)
    index={label:i for i,label in enumerate(ids)}
    # Labels of the spurious crossing in the s=.24623428 checkpoint.
    a,b,c,d,e=[index[j] for j in (1762,1739,1522,1738,1523)]
    x=np.zeros((len(ids),3))
    x[[a,b,c,d,e]]=[[0.,0.,-1.],[0.,0.,1.],[-1.,-1.,0.],[1.,-1.,0.],[0.,1.,0.]]
    tri=np.array([[c,d,e]])
    edge=np.array([[a,b]])
    depth=env.trace._cross_depth
    assert depth(x,tri,edge,0,0)>0.
    assert depth(x,tri,edge,0,0,links)==0.
    other=index[1761]
    x[other]=x[a]
    assert depth(x,tri,np.array([[other,b]]),0,0,links)>0.
    # The periodic seam is one cell wide, never two.
    seam=[index[j] for j in (47,0,239,23,216)]
    assert env.trace._adjacent_faces(links,*seam)
    assert not env.trace._adjacent_faces(links,index[46],*seam[1:])
    # A vertex/triangle candidate should obey exactly the same rule.
    x[a,2]=x[other,2]=0.
    use=np.zeros(len(x),bool)
    use[[a,c,d,e,other]]=True
    pairs=env._items(x,tri,np.empty((0,2),np.int64),use,np.ones(len(x)),1.e-6,links)
    assert len(pairs)==1 and pairs[0,3]==other


def test_cell_links_require_the_full_space_time_bound():
    n,nz=5,6
    nodes=np.arange(n,dtype=float)
    xyz=np.stack(np.meshgrid(nodes,nodes,np.arange(nz),indexing='ij'),axis=-1)
    m=SimpleNamespace(n=n,nz=nz,nodes=nodes,dx=1.,xyz=xyz)
    assert env._certified(m,xyz) is None
    m.corners=True
    v=np.zeros_like(xyz)
    v[...,0]=-xyz[...,0]
    assert env._certified(m,xyz,v,.5) is not None
    assert env._certified(m,xyz,v,1.) is None
    with pytest.raises(ArithmeticError,match='folded'):
        env._certified(m,xyz+2.*v)


def test_same_sheet_uses_continuous_periodic_lift_even_when_image_chords_cross():
    class Bent:
        def images(self,x):
            y=x.copy()
            y[:,0]=abs(y[:,0])
            y[:,2]-=(y[:,0]-2.)**2
            return {'central':(y,np.broadcast_to(np.eye(3),(len(x),3,3)),
                               np.ones(len(x),bool))}
    # The first edge lies below the triangle in the native material
    # coordinates. The nonlinear projection bends their chord through
    # it. Changing the lift must not change the contact decision.
    m=SimpleNamespace(corners=True,length=24.,scale=np.ones(3))
    x=np.array([[2.,-1.,-.1],[2.,1.,-.1],[1.,0.,0.],[3.,0.,0.],[2.,1.,0.]])
    T=np.array([[2,3,4]])
    E=np.array([[0,1]])
    def depth(raw=False):
        return env._depth(env._views(m,Bent(),x,raw),T,E,np.sign(x[:,0]))
    assert depth(True)>0.
    assert depth()==0.
    x[:2,0]*=-1.
    assert depth()>0.    # different sheets, true crossing in common chart
    x[:2,0]*=-1.
    x[1,2]=.05
    assert depth()>0.    # genuine same-sheet crossing over the periodic cut
    expected=depth()
    x[0,2]+=m.length
    assert depth()==pytest.approx(expected,abs=2.e-14)


class Planar:
    """Two displaced planar patches with two overlapping chart names."""
    def images(self,x):
        a=np.rint(x*2.)*.5
        i,j,k=a.T
        live=(abs(i)==1.)&(j>=0.)&(j<=.5)&(k<=1.)
        y=np.column_stack((2.*j,k,np.zeros(len(i))))
        pos=i>0.
        y[pos,0]+=.24
        y[pos,1]+=.51
        y[pos,2]=.03+j[pos]+k[pos]*.5
        patch=(y+(x-a),np.broadcast_to(np.eye(3),(len(x),3,3)),live)
        return {'central':patch,'outer':patch}

    def inverse(self,chart,x,y):
        return x+(y-self.images(x)[chart][0])


def _flat(nz=8):
    n=5
    u=np.linspace(-1.,1.,n)
    x=np.stack(np.meshgrid(u,u,np.arange(nz),indexing='ij'),axis=-1)
    shape=(2,n,n,nz)
    X=np.broadcast_to(x,shape+(3,)).copy()
    m=SimpleNamespace(xyz=x,vol=np.ones(x.shape[:-1]),w=np.ones(x.shape[:-1]),
        coeff=np.zeros_like(x),pair=SimpleNamespace(h=.8),surface=Planar())
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),shape+(4,4))
    Q=np.broadcast_to(np.eye(3),shape+(3,3))
    v=np.zeros_like(X)
    v[...,2]=-.25*X[...,0]
    v[...,0]=.12
    e=np.zeros(shape)
    p=env.mat.evaluate(g,Q,v,m.w,m.coeff,np.array([1.,-1.])[:,None,None,None],heat=e).p
    return m,(X,p,e),g,Q,v


def _check_budget(ck):
    ev=ck['events']
    W=ev[:,4:8]
    legs=ev[:,13:].reshape(-1,4,3)
    I=ck['event_momentum']
    assert np.all(ev[:,11]>0.)
    assert np.all(ck['heat_gain']>=0.)
    assert_allclose(np.sum(I,axis=1),0.,atol=5.e-14)
    assert_allclose(np.sum(np.cross(legs,I),axis=1),0.,atol=5.e-14)
    assert_allclose(np.cross(ev[:,8:11,None].swapaxes(1,2),I),0.,atol=5.e-14)
    assert_allclose(np.einsum('ei,eij,ej->e',W,ck['event_out'],ev[:,8:11]),
                    0.,atol=3.e-13)
    assert_allclose(ck['event_work'].sum(axis=1),0.,atol=3.e-13)
    tau,x,S=env.packets(ck)
    assert_allclose(tau,np.repeat(ev[:,12],4))
    assert_allclose(x,ck['event_ring'].reshape(-1,3))
    assert np.all(np.isfinite(S))
    return S


def test_free_then_one_frictionless_event_per_phase_no_double_chart():
    m,state,g,Q,v=_flat()
    X,P,E=state
    after,checks,_=env.drift(m,.04,state,g,Q,v,m.surface)
    for a,b in zip(after,(X+.04*v,P,E)):np.testing.assert_array_equal(a,b)
    for c in checks:
        assert len(c['events'])==0 and c['gap']==0.
        assert _check_budget(c).shape==(0,3,3)
    (x,p,e),checks,_=env.drift(m,.08,state,g,Q,v,m.surface)
    for c in checks:
        assert c['chart']==['central'] and c['gap']>=-5.e-15
        assert c['events'][0,12]==pytest.approx(.06,abs=2.e-15)
        S=_check_budget(c)
        ev=c['events'][0]
        arms=ev[13:].reshape(4,3)
        arms-=.5*(abs(ev[4:8])@arms)
        expected=env.mat._outer(c['event_momentum'][0],arms)
        assert_allclose(S,expected,atol=1.e-15)
        assert np.max(abs(S))>0.
    assert_allclose(p[0],-p[1])
    assert_allclose(x[0],x[1])
    assert_allclose(e[0],e[1])
    assert e.sum()>0.
    assert_allclose(p[...,:2],P[...,:2],atol=1.e-14)


def test_lift_and_chart_selection_keep_exact_order():
    _,faces,edges=env._mesh(7,30)
    rng=np.random.default_rng(9216)
    y=rng.uniform(-1.,1.,(4*6*30,3))
    side=np.sign(y[:,1])
    use=y[:,2]<.63
    for items in (faces,edges):
        for seam,split in ((1.,False),(-1.,True),(-1.,False)):
            ok=use[items].all(axis=1)
            if split:ok&=(side[items]==side[items[:,:1]]).all(axis=1)
            if seam>=0.:ok&=np.ptp(y[items,0],axis=1)<=seam
            np.testing.assert_array_equal(env._select(items,use,y,side,seam,split),items[ok])


def test_parallel_phases_keep_trajectories_and_contact_history(monkeypatch):
    m,state,g,Q,v=_flat(256)
    monkeypatch.setenv('PORTAL_NR_V17_BACKEND','reference')
    a,ra,ma=env.drift(m,.08,state,g,Q,v,m.surface)
    monkeypatch.delenv('PORTAL_NR_V17_BACKEND')
    b,rb,mb=env.drift(m,.08,state,g,Q,v,m.surface)
    for u,w in zip(a,b):np.testing.assert_array_equal(u,w)
    for left,right in zip(ra,rb):
        assert left['chart']==['central']
        for k in left:np.testing.assert_array_equal(left[k],right[k])
    assert ma==mb


def test_old_edge_support_cannot_pull_separating_branches_together():
    # Both pairs of segments have a plane crossing at t=.01. Only the
    # first crosses from the compression side of the material boundary.
    for direction in (1.,-1.):
        x=np.array([[-1.,0.,0.],[1.,0.,0.],[0.,-1.,.001],[0.,1.,.001]])
        x[:,2]*=direction
        v=np.zeros_like(x)
        v[2:,2]=-.1*direction
        p=v/np.sqrt(1.-np.sum(v*v,axis=1))[:,None]
        g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
        D=np.zeros((4,3,3))
        axis=np.array([[0.,0.,1.]])
        heat=np.zeros(4)
        free=.02*v
        dx,I,ev,_=env._sweep(x,v,.02,np.array([[0,1,2,3,2]],np.int64),
            axis,np.array([True]),np.array([False]),p,g,D,np.zeros_like(p),
            np.ones(4),np.ones(4),heat,axis.copy(),np.zeros(4,np.int64))
        if direction>0.:
            assert len(ev)==1 and I[2,2]>0. and heat.sum()>0.
        else:
            assert not len(ev) and not heat.any() and not I.any()
            np.testing.assert_array_equal(dx,free)


def test_light_node_between_two_compressing_faces():
    # With a small central inertia both constraints must redistribute
    # pressure many times before the common velocity is established.
    face=np.array([[-1.,-1.,0.],[1.,-1.,0.],[0.,1.,0.]])
    x=np.vstack((face,np.zeros(3),face))
    v=np.zeros_like(x)
    v[:3,2]=.01
    v[4:,2]=-.01
    p=v/np.sqrt(1.-np.sum(v*v,axis=1))[:,None]
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(7,4,4)).copy()
    vol=np.array([.25,.25,.5,.025,.25,.25,.5])
    r=np.ones(7)
    heat=np.zeros(7)
    initial=vol@np.sqrt(r*r+np.sum(p*p,axis=1))
    axes=np.array([[0.,0.,1.],[0.,0.,1.]])
    items=np.array([[0,1,2,3,1],[4,5,6,3,0]],np.int64)
    dx,I,events,err=env._sweep(x,v,.002,items,axes,np.ones(2,bool),np.zeros(2,bool),
        p,g,np.zeros((7,3,3)),np.zeros_like(p),r,vol,heat,axes.copy(),np.zeros(4,np.int64))
    assert len(events)>512 and np.all(events[:,12]==0.)
    assert np.all(events[:,11]>0.) and np.all(heat>=0.) and heat.sum()>0.
    assert np.max(abs(v))<3.e-13 and err<1.01e-13
    assert_allclose(I.sum(0),0.,atol=1.e-14)
    assert_allclose(vol@np.sqrt(r*r+np.sum(p*p,axis=1)),initial,rtol=1.e-13)


def test_three_ridges_then_persistent_pressure_on_curved_surface():
    g=ss.bg.Collar(ss.bg.bridge.Rim(slicing=ss.clock()),n=8,nz=24,guard=14,s=0.)
    f=flow.Frame(g,0.)
    m=ss.Solid(g,f,n=9)
    state=m.state0
    sample=lambda t,x:f.spatial(0,x)
    dt=.002
    memory=None
    # Reach the next band of contact. This catches opposite normal
    # loops and chart drift at the second set of nodes.
    for i in range(5):
        state,checks,memory,row=m.advance(state,sample,i*dt,dt,memory=memory)
        if i==0:
            for ck in checks[0]:
                assert ck['chart']==['central','outer','outer']
                ev=ck['events']
                assert np.all(ev[:,12]==0.)
                points=.5*np.einsum('ij,ijk->ik',abs(ev[:,4:8]),ev[:,13:].reshape(-1,4,3))
                assert_allclose(np.sort(points[:,1]),[-np.sqrt(3.),0.,np.sqrt(3.)],atol=1.e-14)
                assert_allclose(points[:,[0,2]],0.,atol=1.e-14)
        assert row['gap']>=-5.e-13
        for half in checks:
            for ck in half:
                _check_budget(ck)
                assert len(ck['events'])<64
        for j,ck in enumerate(checks[-1]):
            assert -ck['gap']==env.crossing_depth(m,state.X[j])
    assert np.count_nonzero(state.heat[0])>6
