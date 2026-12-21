"""Check a nonzero incoming solution, a change of chart and two new steps."""
from types import SimpleNamespace as NS
import numpy as np
import pytest
from numpy.testing import assert_allclose

if __package__:
    from . import impact_stationary_flow as flow,impact_stationary_rays as rays
    from . import impact_bridge_exterior as ex,impact_bridge_slicing as sl
else:
    import impact_stationary_flow as flow,impact_stationary_rays as rays
    import impact_bridge_exterior as ex,impact_bridge_slicing as sl


@pytest.fixture(scope='module')
def frame():
    clock=sl.Slicing(sl.at.Atlas(core=.07875,shoulder=.09075),.732,1.55,.25,True)
    grid=ex.bg.Collar(ex.bg.bridge.Rim(slicing=clock),n=10,nz=48,guard=3,s=.000062)
    return flow.Frame(grid,grid.s)


def make(frame,chart,x,dx=.002):
    # Actual jets and a small, nonconstant synthetic old solution. The
    # observed point is deliberately off-grid in all three coordinates.
    shape=(7,7,7)
    x=np.asarray(x)
    origin=x-dx*np.array([3.29,3.62,3.49])
    grid=origin+dx*np.moveaxis(np.indices(shape),0,-1)
    rng=np.random.default_rng(170)
    p=rng.normal(scale=4.e-6,size=shape+(4,4))
    u=p+p.swapaxes(-1,-2)
    v=20.*u
    site=NS(origin=origin,state=(u,v))
    J,H=frame.jet(chart,grid,retimed=False)
    # Use exactly the incoming Hermite nodal spatial slopes, including
    # the shared fourth-order stencil in an uninterrupted live region.
    active=np.ones(shape,bool)
    grad=[]
    for k in range(3):
        idx,w=rays.fb._slopes(active,np.arange(active.size),k,chart==0)
        d=np.einsum('ij,ijab->iab',w,u.reshape(-1,4,4)[idx])/dx
        grad.append(d.reshape(u.shape))
    U,W=flow.time_pair(u,v,np.stack(grad,axis=3),J,H)
    a,b=frame.reference(chart,grid,retimed=False)
    G,V=flow.time_pair(a,b[...,0,:,:],b[...,1:,:,:],J,H)
    field=NS(active=active,chart=chart,h=dx,site=site,G=G,V=V)
    return NS(steps=0,s=frame.s0,states=[(U,W)],fields=[field],frame=frame)


def step(run,dt):
    u,w=run.states[0]
    rate=run.fields[0].V+w
    acceleration=.03*np.eye(4)
    run.states=[(u+dt*(rate+.5*dt*acceleration),w+dt*acceleration)]
    run.s+=dt
    run.steps+=1


@pytest.mark.parametrize('chart,x',[
    (0,[.208,-.345,.225]),(1,[.03,.92,.144]),(2,[.03,1.12,.45]),
    (3,[.03,.85,.018]),('central',[.004,.008,.011]),('outer',[.003,1.735,.001])])
def test_continuing_rays(frame,chart,x):
    x=np.array(x)
    run=make(frame,chart,x)
    h=rays.History(run,chart)
    g,dg=h.incoming(x)
    J,H=frame.jet(chart,x,retimed=False)
    G,D=flow.transform(g,dg,J,H)
    m,d=h.sample(run.s,x)
    assert_allclose(m,G,atol=1.e-14)
    assert_allclose(d,D,atol=3.e-13)
    for dt in (3.11e-6,4.23e-6):
        step(run,dt)
        h.capture(run)
    report=h.audit(x,steps=5)
    for key in ('metric_handoff','derivative_handoff','tangent_handoff',
                'acceleration_handoff','frequency_handoff','metric_jump',
                'derivative_jump','rhs_jump','frequency_jump'):
        assert report[key]<1.e-11,(key,report[key])
    assert report['interior_knots']==1 and report['affine_advance']>0.
    assert report['null_max']<1.e-9
    # The first short step cannot magnify a spatial discrepancy into a
    # temporal delta function. Test the limit from *inside* that step.
    t=h.t[0]
    eps=1.e-9
    right=(h.sample(t+eps,x)[0]-m)/eps
    assert_allclose(right,d[0],atol=2.e-6,rtol=4.e-6)
    t=h.t[1]+1.2e-6
    m,d=h.sample(t,x)
    eps=5.e-8
    for j in range(4):
        ds,*z=eps*np.eye(4)[j]
        delta=(h.sample(t+ds,x+z)[0]-h.sample(t-ds,x-z)[0])/(2*eps)
        assert_allclose(delta,d[j],atol=5.e-7,rtol=2.e-6)
    # An old public ray stores a common clock and physical rim azimuth.
    k=np.array([1.7,.12,.21,-.85])
    p=g@k
    state=np.r_[x,p,2.8]
    if chart==0:
        state[:3]=x@frame.grid.basis[1:,1:]
        state[3:7]=frame.grid.inv.T@p
    elif chart=='outer':state[3]*=frame.rim.pair.gamma
    actual=h.bridge_state(state)
    assert_allclose(actual,np.r_[x,J.T@p,2.8],atol=1.e-14)
    assert_allclose(np.linalg.solve(G,actual[3:7]),h.handoff(x,k),atol=1.e-13)


def test_knots_windows_and_excision(frame):
    chart,x=3,np.array([.01,.85,.018])
    run=make(frame,chart,x)
    h=rays.History(run,chart,max_frames=2)
    with pytest.raises(ValueError):h.capture(run)
    with pytest.raises(ValueError):h.sample(run.s+1.e-8,x)
    with pytest.raises(ValueError):h.trace(x,np.ones(4))
    for _ in range(3):
        step(run,2.e-6)
        h.capture(run)
    assert len(h.t)==2
    with pytest.raises(ValueError):h.sample(frame.s0,x)
    ix=(3,3,3)
    node=run.fields[0].site.origin+np.array(ix)*h.dx
    G,D=h.sample(run.s,node)
    assert_allclose(G,run.fields[0].G[ix]+run.states[0][0][ix],atol=2.e-13)
    assert_allclose(D[0],run.fields[0].V[ix]+run.states[0][1][ix],atol=1.e-12)
    run=make(frame,chart,x)
    run.fields[0].active[ix]=False
    dead=rays.History(run,chart)
    with pytest.raises(ValueError,match='inactive'):dead.sample(run.s,x)


def test_moving_observer_from_old_archive_with_unequal_steps(frame):
    """An incoming photon and a moving clock meet at a nonzero handoff.

    Use the original public archive (common time) through the last old
    interval. The outer chart's native clock differs by gamma. Compare
    two unrelated partitions of the same new analytic grid trajectory.
    """
    x=np.array([.003,1.735,.001])
    initial=make(frame,'outer',x)
    site=initial.fields[0].site
    p=frame.rim.pair
    h=initial.fields[0].h
    grid=NS(ring=NS(transfer=None),rim=frame.rim)
    c=NS(mesh=NS(dx=h,tangent=False),origin=site.origin,config={},pair=p,
         xyz=site.origin+h*np.moveaxis(np.indices((7,7,7)),0,-1),feedback=None)
    bundle=NS(grid=grid,children=[c],exterior=None)
    u,v=site.state
    for i,t in enumerate((frame.s0-2.31e-5,frame.s0)):
        grid.s,grid.steps=t,2*i
        c.t=(t-frame.rim.exterior_zero())*p.gamma
        c.state=(u+(t-frame.s0)*p.gamma*v,v)
        if not i:legacy=rays.old.History(bundle,'outer')
        else:legacy.capture(bundle)
    incoming=rays.audit.Ray(legacy,7,start=x)
    beam=incoming.y[-1]
    x=beam[:3]
    g,dg=legacy.sample(frame.s0,x)
    inv=np.linalg.inv(g)
    normal=-inv[:,0]/np.sqrt(-inv[0,0])
    tangent=np.eye(4)[1]/np.sqrt(g[1,1])
    observer=(normal+.27*tangent)/np.sqrt(1.-.27**2)
    omega=-observer@beam[3:7]
    clock=np.r_[x,g@observer,4.2]
    results=[]
    for lengths in ((3.7e-6,1.63e-5),(1.21e-5,2.6e-6,5.3e-6)):
        run=make(frame,'outer',np.array([.003,1.735,.001]))
        rec=rays.History(run,'outer',max_frames=4)
        for dt in lengths:
            step(run,dt)
            rec.capture(run)
        y,w=rec.bridge_state(beam),rec.bridge_state(clock)
        G,D=rec.sample(frame.s0,x)
        k=frame.jet('outer',x)[0]
        # The public legacy chart already measures s, including in dg.
        k[0,0]=1.
        H=frame.jet('outer',x)[1]
        a,b=flow.transform(g,dg,k,H)
        assert_allclose(a,G,atol=4.e-14,rtol=0.)
        assert_allclose(b,D,atol=3.e-12,rtol=0.)
        assert_allclose(-np.linalg.solve(G,w[3:7])@y[3:7],omega,atol=3.e-14,rtol=0.)
        assert w[7]==clock[7] and y[7]==beam[7]
        photon=rays.Ray(rec,y,7)
        watch=rays.Ray(rec,w,7)
        assert watch.y[-1,7]>clock[7]
        assert abs(photon.null).max()<1.e-10
        end=watch.y[-1]
        met=rec.sample(rec.t[-1],end[:3])[0]
        assert_allclose(end[3:7]@np.linalg.solve(met,end[3:7]),-1.,atol=1.e-11,rtol=0.)
        results.append(np.stack((photon.y,watch.y)))
    assert_allclose(*results,atol=2.e-12,rtol=0.)


def test_full_atlas_handoff_deep_sampling_and_single_frame_resume():
    """Actual pilot lattice, including a point without a live collar cube."""
    if __package__:from .impact_stationary_full import Full
    else:from impact_stationary_full import Full
    run=Full(resolution=8,azimuth=24)
    deep=run.graph.deep.copy()
    history=rays.History(run,0)
    assert history.coverage.active.all()
    np.testing.assert_array_equal(run.graph.deep,deep)
    x=np.array([-.33919364,-.29965455,.37502933])
    cell=history._cell(x)[0]
    assert not run.graph.active[0].ravel()[cell].all()
    G,D=flow.transform(*run.frame.reference(0,x),*run.frame.jet(0,x))
    a,b=history.sample(run.s,x)
    assert_allclose(G,a,atol=1.e-13,rtol=0.)
    assert_allclose(D,b,atol=1.e-11,rtol=0.)
    # Synthetic smooth increments on the real four-tile graph. The
    # unowned storage stays empty, so a raw tile read would fail here.
    for i,dt in enumerate((2.4e-5,3.5e-5)):
        for field,(u,w) in zip(run.fields,run.states):
            active=field.active
            u[active]+=dt*field.V[active]
            w[active]=0.
        run.s+=dt
        run.steps+=1
        history.capture(run)
        if not i:
            restored=rays.History(run,0)
            a,b=restored.sample(run.s,x)
            c,d=history.sample(run.s,x)
            assert_allclose(a,c,atol=1.e-14,rtol=0.)
            assert_allclose(b,d,atol=1.e-13,rtol=0.)
            assert abs(a-G).max()>1.e-9
        else:restored.capture(run)
    t=restored.t.mean()
    for a,b in zip(restored.sample(t,x),history.sample(t,x)):
        assert_allclose(a,b,atol=1.e-13,rtol=0.)
    report=history.audit(x,steps=3)
    assert report['derivative_jump']==report['frequency_jump']==0.
    assert report['null_max']<1.e-8
    np.testing.assert_array_equal(run.graph.deep,deep)
