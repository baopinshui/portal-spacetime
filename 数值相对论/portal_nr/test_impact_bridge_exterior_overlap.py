"""Independent checks of the common exterior during axial clock overlap."""
from types import SimpleNamespace
import numpy as np
from numpy.testing import assert_allclose,assert_array_equal
import pytest

if __package__:
    from . import impact_bridge_exterior as ex,impact_bridge_slicing as sc
    from . import impact_bridge_exterior_inset as inset,impact_bridge_slicing_audit as audit
    from . import impact_bridge_coupled as coupled,impact_bridge_exterior_corner as corner
else:
    import impact_bridge_exterior as ex,impact_bridge_slicing as sc
    import impact_bridge_exterior_inset as inset,impact_bridge_slicing_audit as audit
    import impact_bridge_coupled as coupled,impact_bridge_exterior_corner as corner


def clock(core=.120,shoulder=.132,inner=.85):
    return sc.Slicing(sc.at.Atlas(core=core,shoulder=shoulder),inner,1.55,.25,True)


@pytest.mark.parametrize('a,lower',[(clock(.09075,.10275,.732),.338),(clock(),.143)])
def test_continuous_bound_and_mixed_jets(a,lower):
    r=sc.bridge.Rim(slicing=a)
    p=r.pair
    t=.03
    rng=np.random.default_rng(273)
    xyz=rng.uniform([-2.7,-1.7,-.15],[2.7,1.7,.15],size=(512,3))
    xyz[:120,2]*=.15
    xyz[:100,1]=0.
    xyz[0]=0.
    x,y,w=xyz.T
    # Include the maximum slope of the outward fall, which is disjoint
    # from the maximum lateral slope used in the analytic bound.
    y[-1]=.5*(a.inner+a.outer)
    x[-1]=0.
    w[-1]=ex.mapping.W(r,t,y[-1])+p.a+.5*r.span
    E,J,H=a.lab_event(t,xyz)
    (T,Z),A,B,C=ex.mapping.jets(r,t,w,y,x)
    assert_allclose(np.column_stack((T,x,y,Z)),E,atol=3.e-15)
    assert_allclose(J,A,atol=3.e-15)
    assert_allclose(H[...,0],B,atol=1.e-13)
    assert np.linalg.det(J).min()>=1.-4.*(p.gamma*p.v)**4-1.e-14
    inv=np.linalg.inv(J)[:,0,:]
    margin=inv[:,0]**2-(inv[:,1:]**2).sum(axis=1)
    assert margin.min()>=audit.exterior_bound(a)>lower
    assert_allclose(margin[-1],a.outer_margin,atol=1.e-14)
    dt=1.e-7
    for i,d in enumerate(dt*np.eye(4)):
        plus=a.lab_event(t+d[0],xyz+d[1:])
        minus=a.lab_event(t-d[0],xyz-d[1:])
        assert_allclose((plus[0]-minus[0])/(2.*dt),J[:,:,i],atol=1.e-8)
        assert_allclose((plus[1]-minus[1])/(2.*dt),H[:,:,:,i],atol=4.e-7)
    delta=ex.mapping.jets(r,t+dt,w,y,x)[2]-ex.mapping.jets(r,t-dt,w,y,x)[2]
    assert_allclose(delta/(2.*dt),C,atol=5.e-5,rtol=1.e-7)


def test_midplane_and_disk_events():
    a=clock()
    r=sc.bridge.Rim(slicing=a)
    p=r.pair
    t=.03
    gap=ex.mapping.W(r,t)
    assert .5*a.atlas.shoulder<gap<a.atlas.core
    q=np.zeros((3,3))
    q[:,2]=[-1.e-9,0.,1.e-9]
    E,J,_=a.lab_event(t,q)
    assert E[1,3]==0. and J[1,0,3]==0.
    assert_allclose(E[0,3],-E[2,3],atol=2.e-16)
    assert_allclose(E[0,0],E[2,0],atol=2.e-16)
    for side in (-1,1):
        target=np.array([side*.5*p.b,0.,side*gap])
        event,lab,_=a.lab_event(t,target)
        B=np.eye(4)
        B[3,0]=-side*p.gamma**2*p.v
        old,K,_=a.disk_event(t,np.zeros(3),side)
        assert_allclose(event,old,atol=2.e-14)
        assert_allclose(lab@B,K,atol=2.e-14)
    stop=(ex.mapping.W(r,0.)-.5*a.atlas.shoulder)/(p.gamma**2*p.v)
    with pytest.raises(ValueError,match='clock ramps'):
        a.lab_event(stop+1.e-6,q)


@pytest.fixture(scope='module')
def grid():
    g=ex.bg.Collar(sc.bridge.Rim(slicing=clock()),n=10,nz=48,guard=14,s=.04)
    d=ex.central.Disk(g,layers=9)
    return ex.Exterior(g,d)


def test_inward_donor_event(grid):
    r=grid.grid.rim
    s=grid.s
    # Include both transverse shoulders. The laboratory positions differ
    # between mouths, yet each is the image of the same throat event.
    x=np.array([[0.,0.,0.],[.1,1.14,0.],[0.,-1.37,0.]])
    for side in (-1,1):
        P,J,H=ex.mapping.disk(grid.disk,s,x,opposite_trace=side==1)
        E,A,B=r.slicing.lab_event(s,P)
        F,C,D=r.slicing.disk_event(s,x,side)
        assert_allclose(E,F,atol=2.e-15)
        assert_allclose(A@J,C,atol=2.e-15)
        assert_allclose(np.einsum('nijk,nja,nkb->niab',B,J,J)+
                        np.einsum('nij,njab->niab',A,H),D,atol=2.e-14)
        Q,L=ex.mapping.unfold(r,s,P,side)
        R,K,_=ex.mapping.disk(grid.disk,s,x,opposite_trace=side!=1)
        assert_allclose(Q,R,atol=2.e-15)
        assert_allclose(L@K,J,atol=2.e-15)


def _connected_time_jet(grid):
    d=grid.disk
    gr=grid.graph(grid.s)
    op=next(a for a in gr.edges[1] if hasattr(a,'host'))
    assert (op.w*(op.host[op.lookup]!=0)).sum()>0.
    x=d.xyz[gr.targets[1]][op.dst]
    rng=np.random.default_rng(642)
    pairs=tuple(tuple(rng.normal(size=a.shape) for a in t.state[:2]) for t in gr.sites)
    def value(step):
        s=grid.s+step
        g=SimpleNamespace(s=s,sites=gr.sites,e=grid,active=gr.active,search=None,lift_search=None)
        P,C,_=ex.mapping.disk(d,s,x)
        weights=corner.Corner(g,P,C,op.dst,connected=True,inward=True)
        return weights.read(tuple((a+step*b,b) for a,b in pairs))[0]
    h=1.e-7
    assert_allclose((value(h)-value(-h))/(2.*h),op.read(pairs)[1],atol=2.e-7,rtol=1.e-7)
    return op,ex.mapping.disk(d,grid.s,x)[0]


def test_connected_time_jet(grid):
    _connected_time_jet(grid)


def test_projected_rim_is_not_a_cut_crossing():
    a=sc.Slicing(sc.at.Atlas(core=.042,shoulder=.060),ramp_fraction=.25,overlap=True)
    r=sc.bridge.Rim(slicing=a)
    g=ex.bg.Collar(r,n=8,nz=32,guard=12,s=.004)
    d=ex.central.Disk(g,layers=7)
    e=ex.Exterior(g,d)
    op,P=_connected_time_jet(e)
    graph=e.graph(e.s)
    # Reconstruct every lifted arm from its live node and verify the
    # actual intersection, independently of the endpoint tests.
    Y=np.zeros((op.size,3))
    for k,j,i,B in op.readers:
        signed=op.host[j]
        m=signed!=0
        if not m.any():continue
        x=graph.sites[k].xyz.reshape(-1,3)[i[m]]
        if k==0:source=ex.mapping.collar(g,g.s,x@g.basis[1:,1:],geometry=False)
        else:
            assert k==1
            trace=(x[:,2]==0.)&(signed[m]<0)
            source=ex.mapping.disk(d,g.s,x,opposite_trace=trace)[0]
        Y[j[m]]=ex.mapping.unfold(r,g.s,source,signed[m])[0]
    row,col=np.nonzero((op.w>0.)&(op.host[op.lookup]!=0))
    assert_array_equal(np.unique(row),np.arange(2))
    idx=op.lookup[row,col]
    sign=-op.host[idx]
    x,y=P[row],Y[idx]
    z=sign*x[:,2]/ex.mapping.W(r,g.s,x[:,1])
    w=sign*y[:,2]/ex.mapping.W(r,g.s,y[:,1])
    fraction=(1.-z)/(w-z)
    assert ((fraction>0.)&(fraction<1.)).all()
    q=x+fraction[:,None]*(y-x)
    center=sign*.5*r.pair.b
    assert (np.hypot(x[:,0]-center,x[:,1])==r.pair.R).all()
    assert (np.hypot(q[:,0]-center,q[:,1])<r.pair.R).all()


def test_native_time_derivatives(grid):
    g=grid.grid
    graph=grid.graph(g.s)
    assert graph.disk_halo is not None and graph.retimed.any()
    # Hold the stencil ownership fixed across the differential check.
    dt=1.e-7
    def ref(s):return ex.mapping.disk_reference(grid.disk,s,graph.disk_halo)
    plus=ref(g.s+dt)[0]
    minus=ref(g.s-dt)[0]
    assert_allclose((plus-minus)/(2.*dt),ref(g.s)[1],atol=2.e-6,rtol=2.e-8)
    assert_array_equal(ref(g.s)[0][graph.active[1]],grid.disk.G[graph.active[1]])
    x=g.xyz[graph.retimed|graph.deep]
    _,J,H,_,C,D=inset.jets(g,g.s,x)
    assert C[:,0,0].min()>0.
    for i,d in enumerate(dt*np.eye(4)):
        plus=inset.jets(g,g.s+d[0],x+d[1:])
        minus=inset.jets(g,g.s-d[0],x-d[1:])
        for k,y in ((0,J[:,1:,i]),(1,H[:,:,:,i]),(3,C[:,0,i]-float(i==0)),(4,D[:,:,:,i])):
            assert_allclose((plus[k]-minus[k])/(2.*dt),y,atol=1.e-5 if k in (1,4) else 2.e-8)


def test_positive_stencils_and_virtual_work(grid):
    gr=grid.graph(grid.s)
    g=grid.grid
    for mask,edges in zip(gr.targets+(gr.deep,),gr.edges+[gr.inset]):
        ids=np.concatenate([op.dst for op in edges])
        assert_array_equal(np.sort(ids),np.arange(mask.sum()))
        for op in edges:
            assert op.w.min()>=0.
            assert_allclose(op.w.sum(axis=1),1.,atol=1.e-11)
            if hasattr(op,'src'):assert gr.active[op.src].ravel()[op.idx].all()
    rng=np.random.default_rng(998)
    pairs=tuple((rng.normal(size=t.state[0].shape),np.zeros_like(t.state[0])) for t in gr.sites)
    fields=gr.exchange(pairs)
    for i in (0,1):
        u=gr.gather(fields[0][0],pairs) if i==0 else fields[1][0]
        mask=gr.targets[i]|gr.active[i]
        if i==0:mask|=gr.deep
        stress=np.zeros_like(u)
        stress[mask]=rng.normal(size=stress[mask].shape)
        original=stress.copy()
        pieces=gr.distribute(stress,receiver=i)
        assert_array_equal(stress,original)
        assert all(not y[~gr.active[k]].any() for k,y in pieces.items())
        receiver=(stress*u).sum()*g.dx**3
        donor=sum((pairs[k][0]*y).sum()*gr.sites[k].dx**3 for k,y in pieces.items())
        assert abs(receiver)>1.e-8
        assert_allclose(receiver,donor,atol=1.e-13,rtol=1.e-12)
    stress[~mask,0,0]=1.
    with pytest.raises(ValueError,match='outside the live'):
        gr.distribute(stress,receiver=1)


def disk_source(grid):
    d=grid.disk
    # This central point is on the common plateau. Its quadratic stencil
    # reaches the halo where weights depend on the stage time.
    S=np.zeros((1,1,1,4,4))
    S[...,1,1]=1.
    c=SimpleNamespace(mesh=SimpleNamespace(tangent=.02,normal_inertia=True,dx=d.dx),
                      pair=grid.grid.rim.atlas.throat,t=grid.s,state=(S,),
                      xyz=np.array([[[[.25,0.,.02]]]]))
    return c,S,d.deposit(c,S)


def test_disk_stage_source(grid,monkeypatch):
    d=grid.disk
    joined=grid.joined(grid.grid,d)
    _,_,raw=disk_source(grid)
    monkeypatch.setattr(d,'source',raw)
    s=grid.s+2.e-5
    stage=ex.exchange.Graph(grid,s,fixed=joined.graph.active)
    pieces=stage.distribute(raw,receiver=1)
    assert {0,1,3}<=pieces.keys()
    old=joined.graph.distribute(raw,receiver=1)
    assert np.max(abs(pieces[1]-old[1]))>1.e-7
    rates,_=joined.rhs(s,joined.state)
    for i,(_,acc) in enumerate(ex._pairs(rates)):
        if i in pieces:
            t=stage.sites[i]
            if i==3:
                t=SimpleNamespace(G=np.broadcast_to(grid.reference(s)[0],acc.shape),state=t.state)
            ix,jump=coupled._jump(t,pieces[i],1.)
            acc[ix]-=jump
        assert np.max(abs(acc))<2.e-12


def test_disk_impulse_moments(grid,monkeypatch):
    c,S,raw=disk_source(grid)
    graph=grid.graph(grid.s)
    pieces=graph.distribute(raw,receiver=1)
    dt=1.e-4
    assert raw[graph.targets[1]].sum()>.3
    expected={i:coupled._jump(graph.sites[i],x,dt) for i,x in pieces.items()}
    for t in graph.sites:
        monkeypatch.setattr(t,'state',tuple(a.copy() for a in t.state))
    event=dict(events=np.zeros((1,13)),event_forces=np.ones((1,1,1)))
    event['events'][:,12]=.25*dt
    c.last_impacts=([event],[])
    c.last_stress=S[...,1:,1:]
    def impulse_flux(c,t,v,dt,events):
        return c.last_stress*events[0]['event_forces'].item()
    monkeypatch.setattr(coupled.elastic,'impulse_flux',impulse_flux)
    peak=coupled._impacts(grid.grid,c,grid.s-.5*dt,dt,False,grid.disk,grid)
    assert peak>0.
    for i,t in enumerate(graph.sites):
        u,v=t.state[:2]
        if i in expected:
            ix,jump=expected[i]
            v[ix]-=jump
            u[ix]-=.25*dt*jump
        assert np.max(abs(v))<2.e-17
        assert np.max(abs(u))<2.e-20


def test_complete_cold_stage(grid):
    joined=grid.joined(grid.grid,grid.disk)
    step=joined.advance(grid.s+1.e-5)
    assert step['s']==grid.s+1.e-5
    assert all(not x.any() for x in joined.state)


def test_nonzero_pulse_across_former_chart_end():
    a=sc.Slicing(sc.at.Atlas(core=.042,shoulder=.060),overlap=True)
    r=sc.bridge.Rim(slicing=a)
    g=ex.bg.Collar(r,n=10,nz=48,guard=14,s=.10945)
    d=ex.central.Disk(g,layers=9)
    exterior=ex.Exterior(g,d)
    joined=exterior.joined(g,d)
    gr=joined.graph
    x,y,z=np.moveaxis(d.xyz,-1,0)
    distance2=(x+1.)**2+y*y
    patch=(z==0.)&(distance2<.3**2)&gr.active[1]
    pulse=1.e-9*np.exp(-distance2/.06**2)*patch
    d.state[0][...,1,2]=d.state[0][...,2,1]=pulse
    fields=gr.exchange(ex._pairs(joined.state))
    assert np.max(abs(fields[0][0][gr.retimed]))>1.e-14
    assert not g.state[0].any() and not exterior.state[0].any()
    end=.10955
    assert ex.mapping.W(r,g.s)>a.atlas.shoulder>ex.mapping.W(r,end)
    row=joined.advance(end)
    joined.commit()
    assert row['s']==end
    assert g.state[0].any() and exterior.state[0].any()
    assert all(np.isfinite(v).all() for v in joined.state)
