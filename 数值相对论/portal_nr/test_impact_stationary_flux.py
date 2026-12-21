"""Stationary spatial density, event timing and signed virial checks."""
import numpy as np
from numpy.testing import assert_allclose,assert_array_equal
from types import SimpleNamespace as NS
import pytest
if __package__:
    from . import impact_stationary_flux as flux,impact_elastic_trial as trial
    from . import impact_stationary_contact as contact,impact_projection as proj
    from . import impact_mesh as mesh,launch_joint as launch
else:
    import impact_stationary_flux as flux,impact_elastic_trial as trial
    import impact_stationary_contact as contact,impact_projection as proj
    import impact_mesh as mesh,launch_joint as launch


def geometry(commuting,*,outer=False):
    if outer:m=trial.mesh.Volume(mesh.Pair(),launch.outer_mesh(.0003))
    else:m=trial.mesh.Volume(trial.Throat(),trial.tilted())
    X=np.broadcast_to(m.x,m.mesh.shape+(3,)).copy()
    A=np.broadcast_to(m.xface,m.mesh.surface+(3,)).copy()
    low=np.minimum(X.reshape(-1,3).min(0),A.reshape(-1,3).min(0))
    high=np.maximum(X.reshape(-1,3).max(0),A.reshape(-1,3).max(0))
    h=m.mesh.dx
    origin=np.floor(low/h)*h-5.*h
    size=tuple((np.ceil((high-origin)/h)+6).astype(int))
    c=NS(material=m,mesh=m.mesh,pair=m.pair,origin=origin,t=.0,
         xyz=np.empty(size+(3,)),state=(np.zeros(size+(4,4)),),
         config=dict(commuting=commuting),scatter=proj.scatter if commuting else mesh.scatter)
    state=(X,m.p0.copy(),A,np.zeros_like(A),np.zeros(m.mesh.shape),np.zeros(m.mesh.surface))
    g=np.broadcast_to(m.g0,m.mesh.shape+(4,4))
    Q=np.broadcast_to(m.q0,m.mesh.shape+(3,3))
    return c,state,g,Q


@pytest.mark.parametrize('matched,outer',[(True,True),(True,False),(False,True)])
def test_shift_clock_and_frozen_bonds(matched,outer):
    c,state,g,Q=geometry(matched,outer=outer)
    m=c.material
    k=m.pair.gamma if outer else 1.
    frame=NS(rim=NS(pair=m.pair))
    c.t=.000024
    m.vround.fill(0.)
    cold=m.ref.dQ.copy()
    X,P,A,pi,heat,face=state
    rng=np.random.default_rng(644)
    D=1.e-5*rng.normal(size=X.shape)
    slip=1.e-5*rng.normal(size=A.shape)
    X[:]=m.x+c.t*m.v0+D
    A[:]=m.xface+c.t*m.v0[...,0,:]+slip
    P+=.01*rng.normal(size=P.shape)
    pi+=.003*rng.normal(size=pi.shape)
    face[:]=.02*rng.random(size=face.shape)
    heat[:]=.02*rng.random(size=heat.shape)
    Q=m.q0+m.gradient(D,slip)
    checks=[{},{}]
    _,act,_,_,f=flux.ob.matter(m,g,Q,P,pi,checks,heat,face)
    raw=flux.ob.return_flux(c,c.t,slip,X,g,pi,checks)
    ref=flux.bond.correction(c,c.t,D,slip,act,X,metric=g,raw_add=raw)
    J=np.eye(4)
    J[0,0]=k
    J[1:,0]=[.12,-.3,.18]
    G=J.T@g@J
    V,a,_,da=flux.ob.constitutive(m,G,Q,P,pi,heat,face)
    stage=NS(velocity=V,face_velocity=V[...,0,:]+da,relative_force=k*f,action=a,g=G)
    result=flux.correction(c,state,stage,frame)
    assert np.max(abs(result))>1.e-6
    assert_allclose(result,k*ref,atol=2.e-13,rtol=1.e-12)
    assert_array_equal(m.ref.dQ,cold)
    assert not result[...,0,:].any() and not result[...,:,0].any()


@pytest.mark.parametrize('matched',[True,False])
def test_contact_and_heat_moments(matched):
    c,state,g,Q=geometry(matched)
    m=c.material
    dt=2.e-5
    v=contact.mat.velocity(g,Q,state[1],m.w,m.c,m.sgn,heat=state[4])
    _,reports,_=contact.drift(m,.5*dt,state,g,Q,v)
    assert all(len(r['events']) for r in reports)
    # Separate the opposite signs in time. Test both half-step origins.
    left,right=[reports[0]],[reports[1]]
    left[0]['events'][:,12]=.125*dt
    right[0]['events'][:,12]=.25*dt
    x=state[0].reshape(-1,3)[[0,1]]
    y=x+np.array([[.002,-.001,.003],[-.004,.006,.001]])
    J=np.array([[.3,.2,-.1],[-.1,.01,.02]])*1.e-10
    bonds=[(x,y,J)]
    full,moment=flux.impulses(c,dt,(left,right),bonds)
    assert_array_equal(full,full.swapaxes(-2,-1))
    assert_array_equal(moment,moment.swapaxes(-2,-1))
    assert not full[...,0,:].any() and not moment[...,0,:].any()
    def impulse(rows):
        z=flux.elastic.impulse_flux(c,0.,None,1.,rows)
        return .5*(z+z.swapaxes(-2,-1))
    l,r=impulse(left),impulse(right)
    wave=flux.impulses(c,dt,(),bonds)[0][...,1:,1:]
    assert_allclose(full[...,1:,1:],l+r+wave,atol=3.e-17)
    assert_allclose(moment[...,1:,1:],dt*(.375*l-.25*r-.5*wave),atol=3.e-22)
    # An independently integrated force moment checks the endpoint
    # virial, its sign and the reference-area normalization.
    expected=-J.T@(y-x)/c.pair.h**2
    assert_allclose(wave.sum((0,1,2))*c.mesh.dx**3,.5*(expected+expected.T),atol=2.e-24)
    if matched:
        assert_allclose(wave,flux.dynamic.wave_stress(c,1.,bonds),atol=1.e-20)
    left[0]['events'][0,12]=dt
    with pytest.raises(ValueError,match='outside its drift'):
        flux.impulses(c,dt,(left,right),[])
