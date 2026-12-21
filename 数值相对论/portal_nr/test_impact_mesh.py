"""CPU patch, virtual-work and causal-coverage tests. No GH time advance."""
import numpy as np
import pytest

if __package__:
    from . import impact_mesh as mesh, impact_solver as solver
else:
    import impact_mesh as mesh, impact_solver as solver


@pytest.fixture(scope='module',params=[(g,scheme) for g in (0.,.35)
                                       for scheme in ('endpoint','sbp','biased','midpoint')])
def collision(request):
    g,scheme=request.param
    return solver.Collision(mesh=mesh.Mesh(grading=g,normal_scheme=scheme))


def test_nested_graded_labels():
    for g in (0.,.01,.35,1.):
        m=mesh.Mesh(grading=g)
        for i in range(1,m.layers+1):
            d=m.reach(i)
            assert d==pytest.approx(m.widths[:i].sum())
            assert m.index(d)==pytest.approx(i)


def test_excess_radii_and_rest_depth():
    pair=mesh.Pair()
    side=np.array([-1.,1.])[:,None]
    args=np.array([[.0,.004,.022,.045],[.001,-.008,.035,.013],[0.,.003,.01,.02]])
    x,J=mesh.positions(pair,side,*args)
    X,Y,Z=np.moveaxis(x,-1,0)
    p,r,d=args
    for s,target in ((side,p),(-side,r)):
        rho=np.hypot(X-s*pair.b/2,Y)
        np.testing.assert_allclose(rho-pair.R,np.broadcast_to(target,Y.shape),atol=5.e-16)
    depth=pair.gamma*side*Z+np.sqrt(pair.a**2-p*p)-pair.a
    np.testing.assert_allclose(depth,np.broadcast_to(d,Y.shape),atol=2.e-16)
    for axis in range(3):
        e=1.e-4*np.eye(3)[axis,:,None]
        ref=sum(c*mesh.positions(pair,side,*(args+j*e))[0]
                for j,c in ((-2,1),(-1,-8),(1,8),(2,-1)))/.0012
        np.testing.assert_allclose(ref,J[...,axis],rtol=1.e-10,atol=1.e-11)


def test_affine_gradient_including_surface_and_edges(collision):
    v=collision.material
    rng=np.random.default_rng(16)
    A=.07*rng.normal(size=(2,2,3,3))
    shift=rng.normal(size=(2,2,3))*.013
    def transform(x):
        delta=np.einsum('abij,b...j->ab...i',A,x)
        return delta+shift.reshape(2,2,*([1]*(x.ndim-2)),3)
    actual=v.gradient(transform(v.x),transform(v.xface))
    expected=np.einsum('abij,b...jk->ab...ik',A,v.q0)
    print('max affine patch error',np.max(abs(actual-expected)))
    np.testing.assert_allclose(actual,expected,rtol=1.e-11,atol=4.e-13)
    assert np.all(v.orientation<0.) and np.all(v.vol>0.) and v.source_error<1.e-10
    # Check the local trace Jacobian used by the nonlinear contact solver.
    face=rng.normal(size=v.mesh.surface+(3,))*.0001
    patch=v.gradient(np.zeros_like(actual[...,0]),face)
    np.testing.assert_allclose(patch[...,0,:,:],mesh.mat._outer(face,v.face_r),atol=1.e-15)
    assert np.all(patch[...,1:,:,:]==0.)


def test_force_and_trace_virtual_work(collision):
    v=collision.material
    rng=np.random.default_rng(369)
    D=.05*v.mesh.depth*rng.normal(size=v.mesh.shape+(3,))
    trace=.05*v.mesh.depth*rng.normal(size=v.mesh.surface+(3,))
    Q=v.q0+v.gradient(D,trace)
    assert np.all(np.linalg.det(Q)*v.orientation>0.)
    velocity=v.v0+.005*rng.normal(size=D.shape)
    state=mesh.mat.evaluate(v.g0,Q,velocity,v.w,v.c,v.sgn)
    body,surface=v.volume_force(state,v.dg0)
    probe=rng.normal(size=D.shape)
    probe_face=rng.normal(size=trace.shape)
    dQ=v.gradient(probe,probe_face)
    dg=np.einsum('...kij,...k->...ij',v.dg0,probe)
    # Keep all four phase/branch balances separate. Otherwise two sign
    # mistakes could cancel between the positive and negative actions.
    act=(np.sum(state.dQ*dQ,axis=(-2,-1))+np.sum(state.dg*dg,axis=(-2,-1)))
    direct=np.sum(act*v.vol,axis=(2,3,4))
    dual=np.sum(body*probe*v.vol[...,None],axis=(2,3,4,5))
    dual+=np.sum(surface*probe_face,axis=(2,3,4))
    print('max virtual work error',np.max(abs(direct-dual)))
    np.testing.assert_allclose(direct,dual,rtol=1.e-12,atol=2.e-17)


def test_scatter_gather_and_metric_variation(collision):
    c=collision
    v=c.material
    h=c.mesh.dx
    rng=np.random.default_rng(921)
    t=.48*c.limit
    shape=c.state[0].shape
    u=rng.normal(size=shape)*2.e-7
    u+=u.swapaxes(-1,-2)
    perturb=rng.normal(size=shape)
    perturb+=perturb.swapaxes(-1,-2)
    D=.003*v.mesh.depth*rng.normal(size=v.mesh.shape+(3,))
    g,dg,xx,xyz=v.metric(t,D,u,c.origin)
    points=xyz.reshape(-1,3)
    pulled,grad=mesh.gather(perturb,points,h,c.origin)
    deposited=np.zeros_like(u)
    test=rng.normal(size=pulled.shape)
    mesh.scatter(deposited,points,h,c.origin,test)
    np.testing.assert_allclose(np.sum(perturb*deposited),np.sum(test*pulled),atol=1.e-10)
    # The B-spline derivative in the matter force must be the derivative
    # of the same basis used by the variational stress deposition.
    count=min(16,len(points))
    r=points[:count]
    for axis in range(3):
        e=1.e-6*h*np.eye(3)[axis]
        dp=mesh.gather(perturb,r+e,h,c.origin)[0]
        dm=mesh.gather(perturb,r-e,h,c.origin)[0]
        np.testing.assert_allclose((dp-dm)/(2.e-6),grad[:count,axis]*h,atol=2.e-7)
    # Test the full coupled source, including the moving reference,
    # determinant weights, volume units and covariant index lowering.
    A,B=c.references(t)
    G=A[0]+(B[0]-mesh.geom.ETA)+u
    trace=np.zeros(c.mesh.surface+(3,))
    Q=v.q0+v.gradient(D,trace)
    state=mesh.mat.evaluate(g,Q,v.v0,v.w,v.c,v.sgn)
    _,change=c.source(xyz,xx,state.dg,G,A,B)
    Ginv=np.linalg.inv(G)
    eu=np.sqrt(-np.linalg.det(G))[...,None,None]*(Ginv@change@Ginv)
    field_work=np.sum(eu*perturb)*h**3
    x0=np.broadcast_to(xx,xyz.shape).reshape(-1,3)
    base=mesh.gather(perturb,x0,h,c.origin)[0].reshape(state.dg.shape)
    delta=state.dg*pulled.reshape(state.dg.shape)-v.ref.dg*base
    matter_work=2.*np.sum(v.vol[...,None,None]*delta)/v.pair.h**2
    print('source work, absolute error',matter_work,abs(field_work-matter_work))
    assert abs(matter_work)>1.e-10
    np.testing.assert_allclose(field_work,matter_work,rtol=1.e-10,atol=2.e-16)


def test_causal_margin_and_initial_contact(collision):
    c=collision
    p,v,m=c.pair,c.material,c.mesh
    # A translated material point sees the same boosted reference, even
    # when the other branch enters its laboratory neighbourhood.
    n=np.array(c.xyz.shape[:3])
    xyz0=v.x.reshape(-1,3)
    for t in (-c.limit,0.,c.limit):
        pos=v.xface+v.v0[...,0,:]*t
        ids,arms,normals,gaps=mesh.contact.overlay(pos.reshape(-1,3),v.top)
        k=np.argmin(gaps)
        np.testing.assert_allclose(gaps[k],-2*p.v*t,atol=3.e-15)
        np.testing.assert_allclose(normals[k],[0.,0.,1.],atol=2.e-15)
        pt=pos.reshape(-1,3)[ids[k]]
        tip=np.sum(arms[k,:,None]*pt*(arms[k]>0.)[:,None],axis=0)
        np.testing.assert_allclose(tip[:2],[0.,np.sqrt(p.R**2-.25*p.b**2)],
                                   atol=m.pitch**2/p.R)
        X=v.x+t*v.v0
        inside=(X.reshape(-1,3)-c.origin)/m.dx
        assert np.min(np.minimum(inside,n-1-inside))>3.
        A,B=c.references(t)
        g=A[0]+(B[0]-mesh.geom.ETA)
        assert np.max(np.linalg.inv(g)[...,0,0])<-.99
        assert np.min(np.linalg.eigvalsh(g[...,1:,1:]))>.95
        for j,s in enumerate((-1,1)):
            ref=mesh.geom.cold(p,t,X[j],s)
            np.testing.assert_allclose(ref[0],v.g0[j],rtol=1.e-13,atol=2.e-14)
            np.testing.assert_allclose(ref[1][...,1:,:,:],v.dg0[j],atol=1.e-12)
    # Continuous geometric label map, independent of the stencil correction
    # used to reproduce affine displacement gradients at the first layer.
    X,Y,Z=xyz0.T
    side=np.broadcast_to(np.array([-1.,1.])[:,None,None,None],v.x.shape[:-1]).ravel()
    P=np.hypot(X-side*p.b/2,Y)-p.R
    R=np.hypot(X+side*p.b/2,Y)-p.R
    depth=p.gamma*side*Z+np.sqrt(p.a**2-P**2)-p.a
    _,J=mesh.positions(p,side,P,R,depth)
    Jinv=np.linalg.inv(J).reshape(v.q0.shape)
    _,gi,beta,a2,_=mesh.mat._metric(v.g0)
    adv=abs(mesh.mat._mv(Jinv,v.v0+beta))
    wave=Jinv@gi@Jinv.swapaxes(-1,-2)
    speed=adv+np.sqrt(a2[...,None]*wave.diagonal(axis1=-2,axis2=-1))
    cp,cr,cd=speed.max(axis=(0,1,2,3))
    # At an incident contact s the projected excess obeys q<=screen(s).
    # For a later observation time t, maximize screen(s)+C*(t-s).
    rate=max(cp,cr)
    t=c.limit
    s=min(t,p.a*p.gamma*p.v/rate**2)
    transverse=solver.incident_screen(p,s)+rate*(t-s)
    normal=max(cd,2*p.gamma*p.v)*t
    print('ct support bound, axis speeds, positive reach, depth',t,(cp,cr,cd),transverse,normal)
    assert transverse<(m.positive-1)*m.pitch
    assert cr*t<(m.negative-1)*m.pitch
    assert normal<m.reach(m.layers-1)
    assert c.xyz[...,1].min()>2.*rate*t


def test_conservative_front_enclosure(collision):
    # Analytic cone bounds over the box, without using point samples.
    # Assumes a continuous outer front in the undisturbed incident metric.
    c=collision
    p,m,v,t=c.pair,c.mesh,c.material,c.limit
    lo,hi=c.xyz.min(axis=(0,1,2)),c.xyz.max(axis=(0,1,2))
    umin=p.a-p.gamma*(max(abs(lo[2]),abs(hi[2]))+p.v*t)
    assert 0.<umin<p.a
    K=np.sqrt(2*(p.a/umin)**2-1.)
    assert p.v*K<1.
    transverse=1./(p.gamma*(1.-p.v*K))
    axial=(K-p.v)/(1.-p.v*K)
    depth=transverse*(K+np.sqrt((p.a/umin)**2-1.))
    # Bound the sagitta error for a barycentric point on any face triangle.
    xy=v.xface[...,:2].reshape(2,-1,2)[:,v.top[0]]
    diameter=np.linalg.norm(xy-np.roll(xy,1,axis=2),axis=-1).max()
    sag=diameter**2/(3*p.R)
    screen=solver.incident_screen(p,t)
    assert t*transverse<=.5*screen
    assert screen<(m.positive-1)*m.pitch
    assert sag+t*transverse<(m.negative-1)*m.pitch
    assert t*max(depth,2*p.gamma*p.v)<m.reach(m.layers-1)
    # Each incident overlap point lies on both expanded radial intervals.
    x=((p.R+screen)**2-(p.R-sag)**2)/(2*p.b)
    ymin=np.sqrt((p.R-sag)**2-.25*p.b**2-x**2)
    ymax=np.sqrt((p.R+screen)**2-.25*p.b**2)
    low=np.array([-x-transverse*t,ymin-transverse*t,-axial*t])
    high=np.array([x+transverse*t,ymax+transverse*t,axial*t])
    clearance=np.minimum(low-lo,hi-high)/m.dx
    print('conservative margin, cells',clearance)
    assert np.min(clearance)>4.
    assert low[1]>0.
