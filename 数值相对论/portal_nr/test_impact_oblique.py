"""Variational and conservative checks of a fixed tilted contact plane."""
from types import SimpleNamespace
import numpy as np
import pytest
from numpy.testing import assert_allclose,assert_array_equal
if __package__:
    from . import impact_oblique as ob, impact_trace as tr, impact_material as mat
    from . import impact_mesh as mesh, impact_throat as throat
else:
    import impact_oblique as ob, impact_trace as tr, impact_material as mat
    import impact_mesh as mesh, impact_throat as throat


@pytest.fixture(scope='module',params=[False,True])
def volume(request):
    return mesh.Volume(throat.Throat(),mesh.Mesh(pitch=.003,depth=.0003,layers=4,
           positive=3,negative=6,tangent=.006,integrate_weight=True,wall=3,
           surface_quadrature=request.param))


def _cold(m):
    D=np.zeros_like(m.p0)
    face=np.zeros(m.mesh.surface+(3,))
    g=np.broadcast_to(m.g0,D.shape[:-1]+(4,4))
    Q=m.q0+m.gradient(D,face)
    slip,pi=ob.seed(m,face,D)
    return D,face,g,Q,slip,pi


@pytest.mark.parametrize('t',[-.0002,0.])
def test_cold_incoming_exact(volume,t):
    m=volume
    D,face,g,Q,slip,pi=_cold(m)
    live,checks=ob.surface(m,t,g,Q,m.p0,face,D,slip,pi)
    v,a,H,ds,dpi=ob.matter(m,g,Q,m.p0,pi,checks)
    assert_array_equal(live,face)
    assert_array_equal(ds,0.)
    assert_array_equal(dpi,0.)
    assert_array_equal(v,np.broadcast_to(m.v0,D.shape))
    assert_array_equal(a.dg,m.ref.dg)
    assert_array_equal(a.dQ,m.ref.dQ)
    assert_array_equal(H,mat._dot(m.p0,m.v0)-m.ref.L)


def test_cold_virtual_work_and_relative_inertia(volume):
    m=volume
    rng=np.random.default_rng(2903)
    D,face,g,Q,slip,pi=_cold(m)
    pi=rng.normal(size=pi.shape)*m.w[...,0,None]
    P=m.p0[...,0,:]
    pa,pb=ob.split(m,P,pi)
    # Independently interpolate two arbitrary virtual displacements.
    # A linear profile has values +1 and -1/3 at the two new nodes.
    u=rng.normal(size=P.shape)
    z=rng.normal(size=pi.shape)
    Z=ob.vector(m,z)
    a,b=(1.,-1./3.) if m.mesh.surface_quadrature else (.75,-.25)
    lhs=.25*mat._dot(pa,u+a*Z)+.75*mat._dot(pb,u+b*Z)
    assert_allclose(lhs,mat._dot(P,u)+mat._dot(pi,z),atol=5.e-16,rtol=1.e-14)
    # Around cold translation the slip inverse inertia is the reciprocal
    # second moment times the projected inverse of the physical mass.
    M=mat.jacobian(g,np.broadcast_to(m.v0,D.shape),*m.M0)[...,0,:,:]
    B=ob.rotation(m)[:2]
    expected=mat._mv(B@np.linalg.inv(M)@B.T,pi)
    expected*=3. if m.mesh.surface_quadrature else 16./3.
    def ds(e):
        return ob.constitutive(m,g,Q,m.p0,e*pi)[3]
    h=1.e-4
    result=(ds(-2*h)-ds(2*h)+8.*(ds(h)-ds(-h)))/(12*h)
    assert_allclose(result,expected,atol=3.e-11,rtol=5.e-10)


def test_deformed_oblique_action(volume):
    m=volume
    rng=np.random.default_rng(125)
    D,face,g,Q,slip,pi=_cold(m)
    g=g.copy()
    def rand(a):
        return rng.normal(size=a.shape)
    dg=rand(g)
    dg+=dg.swapaxes(-1,-2)
    g+=.002*dg
    Q+=.006*rand(Q)
    P=m.p0+.01*m.w[...,None]*rand(m.p0)
    pi=.007*m.w[...,0,None]*rand(pi)
    pi[:,0,0]=0.
    v,a,H,ds=ob.constitutive(m,g,Q,P,pi)
    # Independently split the physical momenta before Legendre inversion.
    c,s=np.cos(m.mesh.angle),np.sin(m.mesh.angle)
    lift=np.stack((c*pi[...,0],pi[...,1],s*pi[...,0]),axis=-1)
    x,y=ob.split(m,P[...,0,:],pi)
    scale=.75 if m.mesh.surface_quadrature else 1.
    assert_allclose(x,P[...,0,:]+4.*scale*lift,atol=1.e-15)
    assert_allclose(y,P[...,0,:]-4./3.*scale*lift,atol=1.e-15)
    def velocity(p):
        return mat.velocity(g[...,0,:,:],Q[...,0,:,:],p,m.w[...,0],m.c[...,0,:],
                            m.sgn[...,0])-m.vround[...,0,:]
    A,B=velocity(x),velocity(y)
    jump=A-B
    assert_allclose(v[...,0,:],.25*A+.75*B,atol=3.e-15)
    assert_allclose(ds[...,0],scale*(c*jump[...,0]+s*jump[...,2]),atol=5.e-15)
    assert_allclose(ds[...,1],scale*jump[...,1],atol=5.e-15)
    if m.mesh.surface_quadrature:
        mean=v[...,0,:]@ob.rotation(m)[:2].T
        face=A@ob.rotation(m)[:2].T
        inner=B@ob.rotation(m)[:2].T
        assert_allclose(mean+ds,face,atol=3.e-15)
        assert_allclose(mean-ds/3.,inner,atol=3.e-15)
        contrast=.25*(face-mean)**2+.75*(inner-mean)**2
        assert_allclose(contrast,ds**2/3.,atol=4.e-18)
    # Vary the material action in the original physical basis, including
    # all four time components of the metric and all nine Q components.
    dQ,dP,dp=rand(Q),rand(P)*m.w[...,None],rand(pi)*m.w[...,0,None]
    def energy(e):
        return ob.constitutive(m,g+e*dg,Q+e*dQ,P+e*dP,pi+e*dp)[2]
    h=1.e-5
    measured=(energy(-2*h)-energy(2*h)+8.*(energy(h)-energy(-h)))/(12.*h)
    predicted=mat._dot(v,dP)-(a.dQ*dQ).sum((-1,-2))-(a.dg*dg).sum((-1,-2))
    predicted[...,0]+=mat._dot(ds,dp)
    assert_allclose(measured/m.w,predicted/m.w,atol=2.e-8,rtol=2.e-9)
    row=2.*np.einsum('...a,...ab->...b',a.dg[...,0,:],g)
    assert_allclose(row[...,0],-H,atol=2.e-14)
    assert_allclose(row[...,1:],P,atol=2.e-14)


def test_loaded_folded_surface_and_reaction(volume):
    m=volume
    D,face,g,Q,slip,pi=_cold(m)
    t=.000015
    pi[...,0]=.0001*m.w[...,0]*np.array([1.,-1.])[:,None,None]
    live,checks=ob.surface(m,t,g,Q,m.p0,face,D,slip,pi)
    Q[...,0,:,:]+=mat._outer(live,m.face_r)
    v,a,H,ds,dpi=ob.matter(m,g,Q,m.p0,pi,checks)
    rate=ob.vector(m,dpi)
    force,traction=m.volume_force(a,np.zeros_like(m.dg0))
    force-=m.volume_force(m.ref,np.zeros_like(m.dg0))[0]
    force[...,0,:]+=rate
    nodal=(m.vol[...,None]*force).sum(axis=(2,3,4))
    x=m.xface+t*m.v0[...,0,:]+live
    for j,check in enumerate(checks):
        ids,weights,n,lam=check['reaction']
        assert check['active']>0 and check['gap']>=-1.e-13
        assert_allclose(check['zforce'],(n[:,2]*lam).sum(),atol=1.e-19)
        scale=.75 if m.mesh.surface_quadrature else 1.
        assert_allclose(ds[j],scale*check['jump']@ob.rotation(m)[:2].T,atol=2.e-15)
        reaction=np.zeros_like(x[j].reshape(-1,3))
        np.add.at(reaction,ids,weights[...,None]*(n*lam[:,None])[:,None])
        reaction=(1.-2.*j)*reaction.reshape(x[j].shape)
        assert_allclose(nodal[j],reaction.sum((1,2)),atol=2.e-17)
        assert_allclose(nodal[j].sum(0),0.,atol=2.e-17)
        assert_allclose(np.cross(x[j],reaction).sum((0,1,2)),0.,atol=2.e-17)
        imbalance=traction[j]-(1.-2.*j)*m.vol[...,0,None]*m.f0[j]+reaction
        assert_allclose(imbalance,m.vol[...,0,None]*rate[j],atol=2.e-17)


@pytest.mark.parametrize('matched',[False,True])
@pytest.mark.parametrize('endpoint',[False,True])
def test_physical_flux_and_angular_momentum(matched,endpoint):
    # Artificial grid with a non-diagonal spatial metric. An xy-only
    # return path loses a finite z component in both raised covectors.
    xyz=np.moveaxis(np.indices((15,16,15)),0,-1)
    h=.73
    x=np.array([5.8,6.2,7.7])*h
    y=np.array([7.9,5.1,7.1])*h
    jump=np.array([.18,.29,.05])
    dpi=np.array([-.28,.44])
    pi=np.array([.15,-.36])
    angle=.67
    weight=1.3
    m=SimpleNamespace(mesh=SimpleNamespace(dx=h,angle=angle,wall=3,surface_quadrature=endpoint),
                      pair=SimpleNamespace(h=.5),
                      vol=np.array([[.25*weight]]),xface=y[None],v0=np.zeros((1,1,3)))
    scatter=tr.impact_projection.scatter if matched else mesh.scatter
    c=SimpleNamespace(material=m,origin=np.zeros(3),scatter=scatter,
                      xyz=xyz*h,config={'commuting':matched})
    checks=[dict(jump=jump,dpi=dpi)]
    g=np.array([[-1.,.08,.1,-.03],[.08,1.,.1,-.08],
                [.1,.1,1.2,.04],[-.03,-.08,.04,.92]])
    stats={}
    raw=ob.return_flux(c,0.,np.zeros((1,3)),x[None,None],g[None,None],
                       pi[None,:],checks,stats)
    def raise_index(q):
        tilt=[np.cos(angle)*q[0],q[1],np.sin(angle)*q[0]]
        return np.linalg.solve(g[1:,1:],tilt)
    F,A=raise_index(dpi),raise_index(pi)*(.75 if endpoint else 1.)
    virial=weight*(np.outer(F,x-y)-np.outer(A,jump))
    assert_allclose(stats['stress_integral'],virial,atol=4.e-15)
    rate=sum((np.roll(raw[...,i],1,i)-np.roll(raw[...,i],-1,i))/(2*h) for i in range(3))
    assert_allclose(rate.sum((0,1,2)),0.,atol=2.e-15)
    torque=weight*(np.cross(x-y,F)-np.cross(jump,A))
    assert_allclose(np.cross(xyz*h,rate).sum((0,1,2))*h**3,torque,atol=5.e-15)
