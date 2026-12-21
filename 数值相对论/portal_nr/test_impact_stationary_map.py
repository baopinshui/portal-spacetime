"""Same-event and time-jet tests on the compact synchronized atlas."""
import numpy as np
import pytest
from numpy.testing import assert_allclose
if __package__:
    from . import impact_stationary_map as sm,impact_stationary_flow as flow
    from . import launch_joint as joint,impact_bridge_exterior as ex
else:
    import impact_stationary_map as sm,impact_stationary_flow as flow
    import launch_joint as joint,impact_bridge_exterior as ex


@pytest.fixture(scope='module')
def grid():
    clock,_=joint.patches(.00006,0.,.0003,False,True,.5,.5,heat_length=.0004,
                          clock_until=.012,compact=True,overlap=True,
                          planning_bytes=16*1024**3)
    return ex.bg.Collar(ex.bg.bridge.Rim(slicing=clock),n=10,nz=48,guard=14,s=.000062)


@pytest.fixture(scope='module')
def graph(grid):
    return ex.Exterior(grid,ex.central.Disk(grid,layers=9)).graph(grid.s)


def check(frame,c,x,d,P,J,H,*,receiver=None,donor=None,opposite=False):
    rec=frame.jet(c,x,retimed=receiver,opposite_trace=opposite)
    src=frame.jet(d,P,retimed=donor)
    A,B=sm.transition(J,H,src,rec)
    assert_allclose(A[...,1:,0],0.,atol=4.e-14)
    assert_allclose(A[...,0,0],1.,atol=1.e-14)
    assert_allclose(A[...,0,1:],0.,atol=1.e-14)
    assert_allclose(A[...,1:,1:],J[...,1:,1:],atol=1.e-14)
    assert_allclose(B[...,0],0.,atol=3.e-12)
    assert_allclose(B[...,:,0,:],0.,atol=3.e-12)
    assert_allclose(B[...,1:,1:,1:],H[...,1:,1:,1:],atol=1.e-13)


@pytest.mark.parametrize('single',[False,True])
def test_every_live_halo_and_material_extension(graph,single):
    """Include halo receivers whose background itself has material stress."""
    g=graph.sites[0]
    frame=flow.Frame(g,graph.s)
    if single:
        frame.single_bank=True
        frame.inertial=1.
        frame.axial_ramp=.30
    for c,tile in enumerate(graph.sites[:3]):
        m=graph.targets[c].copy()
        if c==0:m&=~graph.retimed
        x=tile.xyz[m]
        retimed=graph.disk_halo[m] if c==1 else False
        if c==0:
            assert g.T[m].any()
            P,J,H=sm.mp.collar(g,graph.s,x@g.basis[1:,1:])
        else:P,J,H=sm.mp.disk(tile,graph.s,x)
        check(frame,c,x,3,P,J,H,receiver=retimed)
    for m in (graph.retimed,graph.deep):
        assert m.any()
        x=g.xyz[m]
        P,J,H=sm.inset.jets(g,graph.s,x)[:3]
        check(frame,0,x,1,P,J,H,receiver=True)


@pytest.mark.parametrize('mode',[sm.Frame,flow.Frame])
@pytest.mark.parametrize('s',[0.,.000062])
def test_cut_traces_period_and_vacuum(graph,mode,s):
    g=graph.sites[0]
    frame=mode(g,s,block=3)
    z=np.array([[.4,.23,0.],[-.05,.801,0.],[.21,-1.115,0.],[.11,1.6,0.]])
    for c in (1,2):
        for opposite in (False,True):
            P,J,H=sm.mp.disk(graph.sites[c],s,z,opposite_trace=opposite)
            check(frame,c,z,3,P,J,H,opposite=opposite)
    x=g.xyz[graph.targets[0]&~graph.retimed&~np.any(g.T,axis=(-1,-2))][::69]
    P,J,H=sm.mp.collar(g,s,x@g.basis[1:,1:])
    check(frame,0,x,3,P,J,H,receiver=False)
    y=x.copy()
    y[:,2]+=g.nz*g.dx
    for a,b in zip(frame.jet(0,x),frame.jet(0,y)):
        assert_allclose(a,b,atol=2.e-11)


def test_axial_core_and_outer_boundary(grid):
    f=flow.Frame(grid,grid.s)
    r=grid.rim
    raw=grid.xyz[::2,::2,::5]
    _,_,xi,valid=r.meridian(raw@grid.basis[1:,1:])
    at_rest=~valid|(abs(xi[...,0])<=r.atlas.core)
    assert (~valid).any() and (valid&at_rest).any()
    points=raw[at_rest]
    for c,x in ((0,points),(3,np.array([[0.,.88,1.3],[2.,1.77,-1.32]]))):
        J,H=f.jet(c,x)
        assert_allclose(J,np.broadcast_to(np.eye(4),J.shape),atol=1.e-15)
        assert not H.any()
    assert f.jet(0,np.empty((0,3)))[1].shape==(0,4,4,4)
    assert f.spatial(0,np.empty((2,0,3)))[1].shape==(2,0,3,4,4)


def samples(g):
    return ((0,g.xyz[::10,::8,::9].reshape(-1,3)),
            (1,np.array([[.1,.75,.113],[1.,1.1,-.283],[.3,.9,.002]])),
            (2,np.array([[.1,.75,.113],[1.,1.1,-.35],[.25,.9,.53]])),
            (3,np.array([[.1,.88,.014],[1.,1.15,-.29],[-1.,.64,.83]])),
            ('central',np.array([[.001,.02,.002],[.001,.02,-.002]])),
            ('outer',np.array([[.001,1.73,.012],[0.,1.727,.01]])))


@pytest.mark.parametrize('mode',[sm.Frame,flow.Frame])
def test_analytic_drift_and_reference_jets(grid,mode):
    f=mode(grid,grid.s,block=57)
    h=1.e-7
    for c,x in samples(grid):
        J,H=f.jet(c,x)
        for j in range(3):
            e=h*np.eye(3)[j]
            d=(f.jet(c,x+e)[0]-f.jet(c,x-e)[0])/(2*h)
            assert_allclose(d,H[:,:,:,j+1],atol=2.e-7,rtol=1.e-7)
        plus=mode(grid,grid.s+h).jet(c,x+h*J[:,1:,0])[0]
        minus=mode(grid,grid.s-h).jet(c,x-h*J[:,1:,0])[0]
        assert_allclose((plus-minus)[:,:,0]/(2*h),H[:,:,0,0],atol=2.e-7,rtol=1.e-7)
        G,dG=sm.transform(*f.reference(c,x),J,H)
        g,dg=f.spatial(c,x)
        a,b,q,t=f.anchor(c,x)
        assert_allclose(a,G,atol=1.e-13)
        assert_allclose(g,G,atol=1.e-13)
        assert_allclose(dg,dG[:,1:],atol=1.e-12)
        assert_allclose(b,dG[:,0],atol=1.e-12)
        assert np.isfinite(q).all() and np.isfinite(t).all()
        if mode is sm.Frame:
            for u in (a,b,q):assert not u[:,1:,0].any()


def test_second_rate_in_transported_basis(grid):
    """Independent second difference of g pulled to the evolving basis."""
    f=flow.Frame(grid,grid.s)
    h=5.e-6
    for c,x in samples(grid):
        J,H=f.jet(c,x)
        G,V,Q,_=f.anchor(c,x)
        A=H[:,1:,0,1:]
        points=[]
        for t in (-h,h):
            tmp=flow.Frame(grid,grid.s+t)
            y=x+t*J[:,1:,0]+.5*t*t*H[:,1:,0,0]
            M,N=tmp.jet(c,y)
            points.append((tmp.reference(c,y)[0],M,N[:,1:,0,1:]))
        dA=(points[1][2]-points[0][2])/(2*h)+A@A
        result=[]
        for (b,M,_),t in zip(points,(-h,h)):
            M[:,1:,1:]+=t*A+.5*t*t*dA
            result.append(sm.at.tensor(b,M))
        assert_allclose((result[0]+result[1]-2*G)/h**2,Q,rtol=2.e-5,atol=.006)
        assert_allclose((result[1]-result[0])/(2*h),V,rtol=3.e-6,atol=5.e-6)


def test_deformed_metric_matter_and_light(grid):
    rng=np.random.default_rng(753)
    f=flow.Frame(grid,grid.s)
    for c,x in samples(grid):
        J,H=f.jet(c,x)
        g,dg=f.reference(c,x)
        # Include a nonzero perturbation with its own time derivative.
        p=rng.normal(scale=1.e-4,size=g.shape)
        b=rng.normal(scale=.03,size=dg.shape)
        g+=p+p.swapaxes(-1,-2)
        dg+=b+b.swapaxes(-1,-2)
        G,D=sm.transform(g,dg,J,H)
        a,r=sm.time_pair(g,dg[:,0],dg[:,1:],J,H)
        assert_allclose(G,a,atol=1.e-13)
        assert_allclose(D[:,0],r,atol=2.e-13)
        inv=sm.at.inverse_jet(J,H)
        u,v=sm.transform(G,D,*inv)
        assert_allclose(g,u,atol=3.e-14)
        assert_allclose(dg,v,atol=1.e-12)
        n=len(x)
        _,_,beta,a2,_=sm.mat._metric(g)
        ray=np.ones((n,4))
        ray[:,1:]=-beta
        ray[:,1]+=np.sqrt(a2/g[:,1,1])
        acc=rng.normal(size=ray.shape)
        R,B=sm.at.curve_jet(ray,acc,*inv)
        assert_allclose(np.einsum('ni,nij,nj->n',R,G,R),0.,atol=1.e-13)
        y,z=sm.at.curve_jet(R,B,J,H)
        assert_allclose(y,ray,atol=1.e-14)
        assert_allclose(z,acc,atol=1.e-12)
        Q=np.broadcast_to(np.eye(3),(n,3,3))
        sign=np.where(np.arange(n)%2,1.,-1.)
        w=np.ones(n)
        coeff=np.full((n,3),.1)
        v=-beta+.002
        st=sm.mat.evaluate(g,Q,v,w,coeff,sign,heat=.13*w)
        V,P=sm.material(v,st.p,J)
        hot=sm.mat.evaluate(G,Q,V,w,coeff,sign,heat=.13*w)
        assert_allclose(hot.p,P,atol=3.e-12)
        assert_allclose(hot.L,J[:,0,0]*st.L,atol=3.e-12)
        assert_allclose(sm.material(V,P,J,inverse=True)[0],v,atol=3.e-15)

def test_asymptotic_inertial_flow(grid):
    frame=flow.Frame(grid,grid.s)
    frame.inertial=1.
    frame.single_bank=True
    frame.axial_ramp=.30
    points=np.array([[.122,3.4,.219],[-.317,-3.41,-.298],[.73,2.85,.254]])
    J,H=frame.jet(3,points)
    E,A,D=grid.rim.slicing.lab_event(grid.s,points)
    B,C=sm.slicing.compose(A,D,J,H)
    assert_allclose(B[:2,:,0],[[grid.rim.pair.gamma,0.,0.,0.]]*2,atol=1.e-14)
    assert_allclose(C[:2,:,0,:],0.,atol=1.e-13)
    for j in range(3):
        h=1.e-6
        delta=h*np.eye(3)[j]
        a=frame.jet(3,points+delta)[0]
        b=frame.jet(3,points-delta)[0]
        assert_allclose((a-b)[:,:,0]/(2.*h),H[:,:,0,j+1],rtol=1.e-7,atol=2.e-8)

