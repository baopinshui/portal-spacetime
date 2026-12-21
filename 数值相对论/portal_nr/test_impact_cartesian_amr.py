"""Same-time Cartesian refinement, including thin disk and halo donors."""
from types import SimpleNamespace as NS
import numpy as np
import pytest
from numpy.testing import assert_allclose

if __package__:
    from . import impact_cartesian_amr as amr,impact_stationary_flow as flow
    from . import impact_bridge_slicing as sl,impact_bridge as bridge
else:
    import impact_cartesian_amr as amr,impact_stationary_flow as flow
    import impact_bridge_slicing as sl,impact_bridge as bridge


def field(chart=3):
    clock=sl.Slicing(sl.at.Atlas(core=.009,shoulder=.129),.43,1.67,.32,True)
    grid=NS(rim=bridge.Rim(slicing=clock))
    frame=flow.Frame(grid,0.)
    frame.axial_ramp=.30
    frame.single_bank=True
    shape=(17,19,13)
    h=.075 if chart==1 else .099
    origin=-h*(np.array(shape)//2)
    if chart==3:origin+=np.array([.3,1.66,.1])
    x=origin+h*np.moveaxis(np.indices(shape),0,-1)
    live=np.ones(shape,bool)
    needed=live.copy()
    if chart==1:
        # Central plateaux of the compact moving pair. Only three
        # axial planes own the solution at the cut. The neighbouring
        # planes use the actual retimed halo on the same s slice.
        live=abs(x[...,2])<.10
        needed=abs(x[...,2])<.17
    return NS(chart=chart,frame=frame,h=h,site=NS(origin=origin,xyz=x),
              active=live,needed=needed)


def polynomial(x,order):
    a,b,c=np.moveaxis(x,-1,0)
    u=.2+a+.7*b*c+1.4*a*b*c
    return u if order==1 else u+3.*c**3-.5*a*a*b+1.5*a**3*b*c


@pytest.mark.parametrize('order',[1,3])
@pytest.mark.parametrize('chart',[1,3])
def test_exact_polynomial_and_work_adjoint(chart,order):
    f=field(chart)
    lo,hi=(5,6,5),(10,11,7)
    p=amr.Patch(f,lo,hi,order=order)
    assert p.shape==(15,15,9) and p.requires_halo==(chart==1)
    assert p.h==f.h/2.
    x=f.site.xyz
    u=polynomial(x,order)
    u[~f.needed]=np.nan
    assert_allclose(p.prolong(u),polynomial(p.xyz,order),atol=4.e-14,rtol=0.)
    assert_allclose(p.coverage(p.xyz),p.weight,atol=3.e-14)
    assert np.all((0.<=p.weight)&(p.weight<=1.))
    assert p.weight.max()==1. and not p.weight[p.halo].any()
    assert_allclose(p.xyz[p.interior][::2,::2,::2],x[5:11,6:12,5:8],atol=1.e-15)
    rng=np.random.default_rng(48)
    q=rng.normal(size=f.active.shape+(4,4))
    S=rng.normal(size=p.shape+(4,4))
    for mask in (False,True):
        B=p.restrict(S,active_only=mask)
        left=p.h**3*np.sum(p.prolong(q)*np.where(p.active[...,None,None],S,0.) if mask
                          else p.prolong(q)*S)
        right=f.h**3*np.sum(B*q)
        assert_allclose(left,right,rtol=1.e-13,atol=2.e-15)
        assert_allclose(B.sum((0,1,2))*8.,(S[p.active] if mask else S).reshape(-1,4,4).sum(0),
                        atol=1.e-12)
        assert not B[~f.needed].any()


def test_time_hermite_common_knot_different_parent_steps():
    f=field(1)
    p=amr.Patch(f,(5,6,5),(10,11,7))
    t0,t1,t2=.000062,.000074,.000109
    def pair(t,x):
        y=polynomial(x,3)
        u=(t-t0)*1.e4
        return y*(.2+.6*u-u*u+.3*u**3),1.e4*y*(.6-2.*u+.9*u*u)
    a,b,c=(pair(t,f.site.xyz) for t in (t0,t1,t2))
    left=p.interpolate(a,b,t0,t1,t1)
    right=p.interpolate(b,c,t1,t2,t1)
    for u,v in zip(left,right):np.testing.assert_array_equal(u,v)
    for t in (t0,t0+.23*(t1-t0),t1):
        for q,w in zip(p.interpolate(a,b,t0,t1,t),pair(t,p.xyz)):
            assert_allclose(q,w,rtol=4.e-13,atol=6.e-11)
    with pytest.raises(ValueError):p.interpolate(a,b,t0,t1,t2)


def test_indicators_thin_domain_and_dynamic_overlap():
    f=field(1)
    a=np.zeros(f.active.shape+(4,4))
    b=np.zeros(f.active.shape)
    a[4,5,6,0,0]=15.
    b[11,13,6]=.006
    a[1,1,0]=np.nan
    q=amr.indicator(f,source=a,error=b)
    patches=amr.select(f,q,size=4,maximum=2)
    assert len(patches)==2
    for i,hot in enumerate(((4,5,6),(11,13,6))):
        p=patches[i]
        assert tuple(p.hi-p.lo)==(4,4,2)
        assert p.coverage(f.site.xyz[hot])==pytest.approx(1.)
        assert p.requires_halo and f.needed[p.donor].all()
    assert amr.select(f,q,use_halo=False)==[]
    with pytest.raises(ValueError,match='missing parent donor'):
        amr.Patch(f,patches[0].lo,patches[0].hi,use_halo=False)
    f.needed[4,5,4]=False
    assert not any(p.coverage(f.site.xyz[4,5,6]) for p in amr.select(f,q))
    f.needed[4,5,4]=True
    old=patches[0]
    new=amr.Patch(f,old.lo+(1,0,0),old.hi+(1,0,0))
    parent=(np.full(q.shape,1.5),np.full(q.shape,-3.))
    prior=(np.full(old.shape,7.),np.full(old.shape,11.))
    for v in prior:v[old.halo]=np.nan
    _,(u,w)=amr.regrid([new],parent,[(old,prior)])[0]
    assert np.isfinite(u).all() and np.isfinite(w).all()
    assert_allclose(u[2:-4,2:-2,2:-2],7.)
    assert_allclose(w[2:-4,2:-2,2:-2],11.)
    assert_allclose(u[new.halo],1.5)
    assert_allclose(w[new.halo],-3.)


@pytest.mark.parametrize('chart',[1,3])
def test_same_event_reference_on_real_pair_geometry(chart):
    f=field(chart)
    p=amr.Patch(f,(5,6,5),(10,11,7))
    G,V,T,Q=p.reference()
    assert p.reference()[0] is G
    assert np.all(np.linalg.inv(G)[...,0,0]<0.)
    g,v,q,t=f.frame.anchor(chart,p.xyz[::2,::2,::2])
    for a,b in zip((G,V,T,Q),(g,v,t,q)):
        assert_allclose(a[::2,::2,::2],b,atol=1.e-12)
    if chart==1:
        # Independent images of the cut are one event. The two jets
        # transformed to the stationary disk coordinates agree.
        pts=p.xyz[3:-3,3:-3,p.width+2].reshape(-1,3).copy()
        pts[:,2]=0.
        mp=flow.base.mp
        d=NS(grid=f.frame.grid,outward=False)
        for opposite in (False,True):
            y,J,H=mp.disk(d,f.frame.s0,pts,opposite_trace=opposite)
            A,B=flow.transition(J,H,f.frame.jet(3,y),f.frame.jet(1,pts))
            assert_allclose(A[:,1:,0],0.,atol=1.e-13)
            assert_allclose(B[...,0],0.,atol=1.e-11)


def test_actual_collar_four_intersections_and_only_required_ghosts():
    """The four initial exterior contacts sit on the final active plane."""
    if __package__:
        from . import impact_bridge_exterior as ex,impact_stationary_grid as sg
        from .impact_stationary_support import exterior_pad
    else:
        import impact_bridge_exterior as ex,impact_stationary_grid as sg
        from impact_stationary_support import exterior_pad
    clock=sl.Slicing(sl.at.Atlas(core=.009,shoulder=.129),.43,1.67,.32,True)
    grid=ex.bg.Collar(bridge.Rim(slicing=clock),n=8,nz=24,guard=14,s=0.)
    d=ex.central.Disk(grid,layers=9,radius=grid.rim.pair.R-1.75*grid.dx)
    e=ex.Exterior(grid,d,pad=exterior_pad(grid))
    a,*others=e.graph(0.).active
    a=a&(abs(grid.xyz[...,1])<2.*grid.rim.pair.a+.1*grid.dx)
    graph=sg.freeze(ex.exchange.Graph(e,0.,fixed=(a,*others)))
    frame=flow.Frame(grid,0.)
    frame.axial_ramp=.30
    frame.single_bank=True
    fields=[]
    states=[]
    for i,tile in enumerate(graph.sites):
        live=graph.active[i]
        q=np.broadcast_to(np.eye(4)*(i+1),live.shape+(4,4))
        fields.append(NS(h=tile.dx,chart=i,site=tile,frame=frame,active=live,
                         needed=live|graph.targets[i],V=q))
        states.append((q,2.*q))
    run=NS(fields=fields,graph=graph)
    f=fields[0]
    deep=graph.deep.copy()
    initial=f.needed.copy()
    amr.ensure_collar(run)
    patches=amr.select(f,amr.contact_score(f),size=6,maximum=4,order=1)
    assert len(patches)==4
    a,L=grid.rim.pair.a,grid.nz*grid.dx
    X=np.array([[-a,-a,L/6.],[a,-a,L/3.],[a,-a,2*L/3.],[-a,-a,5*L/6.]])
    assert_allclose(sum(p.coverage(X) for p in patches),.5,atol=1.e-13)
    u,w=amr.borrow(run,states,patches)[0]
    requested=np.zeros_like(initial)
    for p in patches:
        requested[p.donor]=True
        assert p.start[2]>=0 and p.stop[2]<=2*(grid.nz-1)
        assert_allclose(p.coverage(p.xyz),p.weight,atol=2.e-14)
        G,V,T,Q=p.reference()
        assert np.all(np.linalg.inv(G)[...,0,0]<0.)
        assert np.isfinite(Q).all() and np.isfinite(T).all()
        j=p.active
        ref,D=flow.transform(*frame.reference(0,p.xyz[j]),*frame.jet(0,p.xyz[j]))
        assert_allclose(ref,G[j],atol=1.e-13)
        assert_allclose(D[:,0],V[j],atol=1.e-12)
    missed=requested&~initial
    assert missed.sum()==4
    expected=np.zeros_like(w[missed])
    for op in graph._extension(missed):
        expected[op.dst]=op.read([(a,b+m.V) for (a,b),m in zip(states,fields)])[1]
    assert_allclose(w[missed]+f.V[missed],expected,atol=4.e-13)
    assert_allclose(u[missed]*3.,expected,atol=4.e-13)
    # Restart from the same index-only layout and repeat the transfer.
    restored=[amr.Patch(f,p.lo,p.hi,order=p.order,halo=p.width) for p in patches]
    v,z=amr.borrow(run,states,restored)[0]
    np.testing.assert_array_equal(u,v)
    np.testing.assert_array_equal(w,z)
    np.testing.assert_array_equal(graph.deep,deep)
    np.testing.assert_array_equal(f.needed,initial)
