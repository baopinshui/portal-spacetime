"""Independent audits of surface impulse and event transport. CPU only."""
from types import SimpleNamespace
import numpy as np
from numpy.testing import assert_allclose,assert_array_equal
import pytest
if __package__:
    from . import impact_elastic_trace as e,impact_elastic_trial as cases,impact_projection as proj
else:
    import impact_elastic_trace as e,impact_elastic_trial as cases,impact_projection as proj


@pytest.mark.parametrize('tilt',[0.,.27])
def test_impulse(tilt):
    n=np.array([tilt,0.,np.sqrt(1.-tilt**2)])
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
    g[:,0,2]=g[:,2,0]=.1*tilt
    g[:,2,2]=1.+.5*tilt
    Q=g[:,1:,1:].copy()
    Q[:,0,2]=.4*tilt
    w=np.linspace(.4,1.,4)
    coeff=.12*np.eye(4,3)
    v=np.array([[.04,.2,.74],[0.,-.17,.63],[.03,.04,-.54],[-.21,.08,-.5]])
    weights=np.array([-.3,-.7,.41,.59])
    V=np.array([.2,.27,.7,.9])
    args=w,coeff,np.ones(4)
    mass=e.mat.mass_terms(g,Q,*args)
    p=e.mat.momentum(g,v,*mass)
    J,after,err,work=e._impulse(p,g,*mass,V,weights,n)
    assert J>0. and abs(err)<1.e-13 and max(np.linalg.norm(after,axis=-1))<1.
    def action(y):
        a=e.mat.evaluate(g,Q,y,*args)
        return a.p,V*(e.mat._dot(a.p,y)-a.L)
    p0,H0=action(v)
    p1,H1=action(after)
    assert_allclose(H1-H0,work,rtol=1.e-12,atol=1.e-13)
    assert_allclose(V@(p1-p0),0.,atol=1.e-13)
    assert_allclose(V[:,None]*(p1-p0),J*weights[:,None]*n[None,:],atol=1.e-13)
    assert_allclose(H1.sum(),H0.sum(),atol=5.e-13,rtol=1.e-13)
    assert weights@after@n>0.


@pytest.mark.parametrize('axis',[1.,-1.])
def test_earliest_crossing(axis):
    # A fast vertex pierces a stationary triangle halfway through a drift.
    x=np.array([[-1.,-1.,.4],[2.,-1.,.4],[-1.,2.,.4],[0.,0.,-.4]])
    v=np.array([[0.,0.,-.8]]*3+[[0.,0.,.8]])
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
    mass=e.mat.mass_terms(g,g[:,1:,1:],np.ones(4),np.zeros((4,3)),np.ones(4))
    P=e.mat.momentum(g,v,*mass)
    dx,dp,events,error,peak=e._flight(x,v,1.,np.array([[0,1,2,3,0]]),np.array([0.,0.,axis]),P,g,*mass,np.ones(4))
    assert len(events)==1 and events[0,12]==pytest.approx(.5,abs=1.e-15)
    assert peak<1. and error<1.e-13
    assert_allclose(dp.sum(0),0.,atol=1.e-14)
    assert np.all(.4+dx[:3,2]>-.4+dx[3,2])
    roots=np.zeros(4)
    n=e._roots(1.,-1.5,.66,-.08,roots)
    assert n==3
    assert_allclose(roots[:n],[.2,.5,.8],atol=5.e-15)


def test_throughgoing_edge_and_grazing_endpoint():
    x=np.array([[-1.,-1.,0.],[2.,-1.,0.],[-1.,2.,0.],[0.,0.,-.25],[0.,0.,.75]])
    tri=np.array([[0,1,2]])
    edge=np.array([[3,4]])
    assert e._cross_depth(x,tri,edge,0,0)==pytest.approx(.25)
    x[3,2]=0.
    assert e._cross_depth(x,tri,edge,0,0)==0.


def test_outer_turn_through_vertical_and_physical_crossing():
    m=SimpleNamespace(mesh=SimpleNamespace(wall=0),top=e.ct.topology(3,2))
    side=np.zeros((2,3,2,3))
    side[0,:,:,0]=np.array([0.,1.,1.])[:,None]
    side[0,:,:,2]=np.array([-1.,-1.,-2.])[:,None]
    side[0,:,:,1]=[0.,1.]
    side[1,:,:,0]=np.array([1.3,.8,.3])[:,None]
    side[1,:,:,1]=[.1,.9]
    before=side.copy()
    assert e.gap(m,side)==0.
    assert_array_equal(side,before)
    side[1,:,:,2]=-1.4
    assert e.gap(m,side)<-.01
    side[0,2]=side[0,1]
    with pytest.raises(ArithmeticError,match='collapsed material'):
        e.gap(m,side)


def material():
    m=cases.mesh.Volume(cases.Throat(),cases.tilted())
    m.gather=cases._incoming
    return m


def test_cold_and_midpoint_order():
    m=material()
    start=-.00005
    y=e.seed(m)
    for f in e.advance(m,start,y,np.zeros(3),None,start+.000002)[0]:
        assert_array_equal(f,0.)
    y[1][0,0,2,3,3,2]=.003*m.w[0,2,3,3]
    y[3][1,0,1,5,0]=.001*m.w[0,1,5,0]
    results=[]
    for n in (1,2,4):
        t=start
        Y=y
        for j in range(n):
            dt=.000004/n
            Y,r=e.advance(m,t,Y,np.zeros(3),None,t+dt,cfl=.2)
            assert sum(r['events'])==0
            assert r['dt']==pytest.approx(dt,abs=1.e-15)
            t+=dt
        results.append(np.concatenate([z.ravel() for z in Y]))
    d=[np.linalg.norm(x-y) for x,y in zip(results[:-1],results[1:])]
    assert 3.6<d[0]/d[1]<4.4


def test_three_true_tilted_steps():
    m=material()
    y=e.seed(m)
    peak=0.
    total=0
    for j in range(3):
        dt=.000002
        before=tuple(f.copy() for f in y)
        out,r=e.advance(m,j*dt,y,np.zeros(3),None,(j+1)*dt,cfl=.2)
        for x,z in zip(y,before):assert_array_equal(x,z)
        peak=max(peak,r['peak'])
        total+=sum(r['events'])
        assert r['gap']>=-1.e-15
        assert max(abs(r['energy']))<1.e-7
        y=out
    assert .8<peak<1. and total>0


def test_commuting_impulse_centroid_path():
    # Analytic four-legged x-normal impact. The residual at coincident
    # contact points must cancel. Compare the raw path to a separate
    # deposition of the impulse at every physical cell centroid.
    xyz=np.moveaxis(np.indices((18,18,18)),0,-1)
    c=SimpleNamespace(mesh=SimpleNamespace(dx=1.),pair=SimpleNamespace(h=1.),xyz=xyz,
                      config={'commuting':True},scatter=proj.scatter,origin=np.zeros(3))
    ev=np.zeros((1,25))
    ev[0,4:8]=[-.5,-.5,.5,.5]
    ev[0,13:]=np.array([[8.,7.,8.],[8.,9.,8.],[8.,8.,7.],[8.,8.,9.]]).ravel()
    F=np.zeros((1,4,3))
    F[0,:,0]=ev[0,4:8]
    x=np.array([[[7.4,7.,8.],[7.5,9.,8.],[8.3,8.,7.],[8.31,8.,9.]]])
    check=[dict(events=ev,event_centers=x,event_forces=F)]
    h=.12
    out=e.impulse_flux(c,0.,None,h,check)*h
    assert_allclose(out.sum((0,1,2)),np.einsum('ni,nj->ij',F[0],x[0]),atol=1.e-14)
    actual=sum((np.roll(out[...,i],1,i)-np.roll(out[...,i],-1,i))*.5 for i in range(3))
    dst=np.zeros((18,18,18,4,4))
    tensor=np.zeros((4,4,4))
    tensor[:,0,1:]=F[0]
    proj.scatter(dst,x[0],1.,c.origin,tensor)
    assert_allclose(actual,dst[...,0,1:],atol=1.e-13)


@pytest.mark.parametrize('sgn',[1.,-1.])
@pytest.mark.parametrize('boost',[128.,2048.,1.e5,1.e7])
def test_oblique_ultrarelativistic_free_surface(sgn,boost):
    # A uniform pressure-free state in a translated, anisotropic chart.
    R=np.array([[1.1,-.12,.15],[.24,.94,-.1],[-.12,.19,1.27]])
    alpha=1.25
    J=np.eye(4)
    J[1:,1:]=R
    J[1:,0]=R@np.array([.2,.1,-.06])
    J[0,0]=alpha
    g=J.T@np.diag([-1.,1.,1.,1.])@J
    Q=np.linalg.solve(R,np.diag([1.,1.,1./boost]))
    P=sgn*R.T@np.array([0.,0.,12.*np.sqrt(boost*boost-1.)])
    y=np.linalg.solve(J,np.array([1.,0.,0.,np.sqrt(1.-1./boost**2)]))
    expected=6.*sgn*alpha*boost*np.outer(y,y)
    v,m=e.mat.canonical(g,Q,P,1.,np.zeros(3),sgn)
    assert_allclose(v,y[1:]*alpha,rtol=2.e-14,atol=1.e-15)
    assert_allclose(m.p,P,rtol=2.e-14)
    assert_allclose(m.L*boost,-12.*alpha*sgn,rtol=2.e-14)
    assert_allclose(m.dg,expected,rtol=5.e-14,atol=1.e-13)
    assert_allclose(m.dQ,0.,atol=2.e-15*boost)
    assert np.r_[1.,v]@g@np.r_[1.,v]<0.


def test_canonical_strained_and_reflected():
    g=np.diag([-1.,1.,1.,1.])
    Q=np.array([[.97,-.05,.01],[.03,-1.05,-.02],[.02,.05,.93]])
    w=.85
    coeff=np.array([.05,.12,-.13])
    v=np.array([.6,0.,.8])*np.sqrt(1.-1./100.**2)
    for sgn in (1.,-1.):
        direct=e.mat.evaluate(g,Q,v,w,coeff,sgn)
        z,recovered=e.mat.canonical(g,Q,direct.p,w,coeff,sgn)
        assert_allclose(z,v,rtol=3.e-14,atol=1.e-15)
        for a,b in zip(direct,recovered):
            assert_allclose(a,b,rtol=3.e-12,atol=1.e-13)


def test_nonadjacent_self_contact_broad_phase():
    p=np.array([[-1.,-1.,0.],[2.,-1.,0.],[-1.,2.,0.],[0.,0.,-.0002]])
    x=np.vstack((p,p+np.array([0.,0.,4.])))
    tri=np.array([[0,1,2]])
    edge=np.array([[0,1],[1,2],[2,0]])
    assert set(map(tuple,e._candidates(x,tri,edge,.0003)))=={(0,1,2,3,0),(4,5,6,7,0)}
    assert not len(e._candidates(x,tri,edge,.0001))


@pytest.mark.parametrize('boost',[4096.,1.e7])
def test_ultrarelativistic_head_on_reflection(boost):
    # O(Gamma^3) tangent stiffness must not send a Newton trial outside
    # the representable timelike range. The reflected solution is exact.
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
    Q=np.array([np.diag([1.,1.,1./boost])]*4)
    w=np.array([-.5,-.5,.5,.5])
    p=np.zeros((4,3))
    p[:,2]=-24.*w*np.sqrt(boost**2-1.)
    mass=e.mat.mass_terms(g,Q,np.ones(4),np.zeros((4,3)),np.ones(4))
    J,v,err,work=e._impulse(p,g,*mass,np.ones(4),w,np.array([0.,0.,1.]))
    assert_allclose(J,4.*p[0,2],rtol=5.e-15)
    assert_allclose(v[:,2],2.*w*np.sqrt(1.-1./boost**2),rtol=5.e-15)
    assert abs(err)<1.e-13 and np.max(abs(work))<1.e-13*J
