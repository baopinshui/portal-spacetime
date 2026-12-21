"""Single-slice handoff, reference preload, power and fixed-domain impacts."""
from types import SimpleNamespace
import json
import numpy as np
import pytest

if __package__:
    from . import impact_stationary_matter as sm,impact_stationary_map as atlas
    from . import impact_mesh as grid,impact_elastic_trial as trial,launch_joint as launch
else:
    import impact_stationary_matter as sm,impact_stationary_map as atlas
    import impact_mesh as grid,impact_elastic_trial as trial,launch_joint as launch


def _case(center=False):
    p,m=(trial.Throat(),trial.folded(.0003)) if center else (
          grid.Pair(),launch.outer_mesh(.0003,.5,.024))
    v=grid.Volume(p,m)
    state=trial.law.seed(v,True)
    c=SimpleNamespace(material=v,mesh=m,t=0.,
                      state=(None,None,*state[:2],None,None,*state[2:]))
    def sample(t,x):
        a,b,_=grid.geom.cold(p,t,x,-1)
        d,e,_=grid.geom.cold(p,t,x,1)
        return a+(d-grid.geom.ETA),b+e
    return v,sm.from_collision(c),sample


@pytest.mark.parametrize('central',[False,True])
def test_handoff_under_spatially_varying_shift(central):
    m,s,sample=_case(central)
    k=1. if central else m.pair.gamma
    rest=sm.evaluate(m,s,sample,0.)
    np.testing.assert_allclose(rest.velocity,np.broadcast_to(m.v0,s.P.shape),atol=2.e-14)
    assert abs(rest.force).max()<1.e-9 and abs(rest.relative_force).max()<1.e-9
    rng=np.random.default_rng(51)
    s=s._replace(P=s.P+m.w[...,None]*1.e-5*rng.normal(size=s.P.shape),
                 pi=s.pi+m.w[...,0,None]*1.e-5*rng.normal(size=s.pi.shape),
                 heat=s.heat+m.w*.0003,face_heat=s.face_heat+m.w[...,0]*.0002)
    def new(t,x):
        g,d=sample(t,x)
        return atlas.transform(g,d,*atlas.normal_jet(g,d,k))
    a=sm.evaluate(m,s,sample,0.)
    b=sm.evaluate(m,s,new,0.,rate_scale=k)
    g,d=sample(0.,s.X.reshape(-1,3))
    J,K=atlas.normal_jet(g,d,k)
    J=J.reshape(a.g.shape)
    K=K.reshape(a.g.shape+(4,))
    w=J[...,1:,0]
    np.testing.assert_allclose(b.velocity,a.velocity*k-w,atol=1.e-14)
    np.testing.assert_allclose(b.face_velocity,a.face_velocity*k-w[...,0,:],atol=1.e-14)
    np.testing.assert_allclose(b.H,k*a.H-sm.mat._dot(s.P,w),atol=2.e-14)
    shift=np.einsum('...ji,...j->...i',K[...,1:,0,1:],s.P)
    np.testing.assert_allclose(b.force,k*a.force+shift,atol=2.e-10,rtol=3.e-10)
    np.testing.assert_allclose(b.relative_force,k*a.relative_force,atol=2.e-10,rtol=3.e-10)
    np.testing.assert_allclose(J@b.stress@J.swapaxes(-1,-2),k*a.stress,atol=1.e-20,rtol=2.e-12)


def _jet(t,x):
    g=np.broadcast_to(grid.geom.ETA,(len(x),4,4)).copy()
    d=np.zeros((len(x),4,4,4))
    g[:,0,0]+=.018*t+.003*x[:,0]
    g[:,0,2]=g[:,2,0]=.015*x[:,1]
    d[:,0,0,0]=.018
    d[:,1,0,0]=.003
    d[:,2,0,2]=d[:,2,2,0]=.015
    return g,d


def test_virtual_work_including_preload_streams_and_metric():
    m,s,_=_case()
    t=.23
    rng=np.random.default_rng(563)
    def field(a):return rng.normal(size=a.shape)
    s=s._replace(X=s.X+2.e-7*field(s.X),A=s.A+1.e-7*field(s.A),
                 pi=m.w[...,0,None]*.005*field(s.pi),heat=s.heat+m.w+.03,
                 face_heat=s.face_heat+m.w[...,0]+.04)
    dx,dp=field(s.X)*1.e-4,field(s.P)*m.w[...,None]*.1
    da,dr=field(s.A)*1.e-4,field(s.pi)*m.w[...,0,None]*.1
    stage=sm.evaluate(m,s,_jet,t,rate_scale=1.17)
    dot=sm.mat._dot
    expected=(m.vol*(dot(stage.velocity,dp)-dot(stage.force,dx))).sum(axis=(1,2,3,4))
    change=dot(stage.face_velocity-stage.velocity[...,0,:],dr)-dot(
        stage.relative_force,da-dx[...,0,:])
    expected+=(m.vol[...,0]*change).sum(axis=(1,2,3))
    expected+=stage.report['metric_power']
    def energy(h):
        u=sm.State(s.X+h*dx,s.P+h*dp,s.A+h*da,s.pi+h*dr,*s[4:])
        return np.asarray(sm.evaluate(m,u,_jet,t+h,rate_scale=1.17).report['energy'])
    e=1.e-5
    np.testing.assert_allclose((energy(e)-energy(-e))/(2.*e),expected,atol=1.e-14,rtol=5.e-7)
    terms=[]
    new,report=sm.kick(m,s,_jet,t,dp*.01,rate_scale=1.17,work=lambda x,H:terms.append(H.sum()))
    assert sum(terms)==pytest.approx(report['work'],rel=1.e-12,abs=1.e-25)
    measured=sm.evaluate(m,new,_jet,t,rate_scale=1.17)
    np.testing.assert_allclose(np.subtract(measured.report['energy'],stage.report['energy']),
                               report['phase_work'],atol=1.e-20)
    for i in (0,2,3,4,5):np.testing.assert_array_equal(new[i],s[i])


def test_two_swept_drifts_and_wave_heat_agree_with_original_patch():
    m,s,sample=_case()
    m.gather=trial._incoming
    initial=trial.law.seed(m,True)
    old,row=trial.law.advance(m,0.,initial,np.zeros(3),None,1.e-6,.1,heat_length=.0004)
    deposits=[]
    wave_flux=[]
    stage=sm.evaluate(m,s,sample,0.)
    new,(L,R),memory,report=sm.advance(m,s,sample,0.,1.e-6,initial=stage,heat_length=.0004,
        deposit=lambda t,state,a:deposits.append((t,state.X.shape,a.stress.shape)),
        flux=lambda x,y,j:wave_flux.append(len(x)))
    assert deposits==[(.5e-6,s.X.shape,stage.g.shape)]
    assert sum(wave_flux)>0
    assert len(memory)==2 and len(L)==len(R)==2
    assert sum(report['events'])>0 and report['gap']>-1.e-14
    assert abs(np.asarray(report['energy_defect'])).max()<1.e-15
    np.testing.assert_allclose(report['impulse'],row['J'],rtol=2.e-8,atol=1.e-20)
    np.testing.assert_allclose(new.X,m.x+1.e-6*m.v0+old[0],atol=5.e-15,rtol=0.)
    np.testing.assert_allclose(new.P,m.p0+old[1],atol=1.e-11,rtol=2.e-10)
    np.testing.assert_allclose(report['heat'],trial.law.stored(m,old),rtol=2.e-8,atol=1.e-20)
    json.dumps(report,allow_nan=False)


def test_translated_absolute_chart_no_incident_clock_or_boundary(monkeypatch):
    m,s,_=_case()
    def sample(t,x):return grid.geom.ETA,np.zeros((3,4,4))
    def forbidden(*args,**kwargs):raise AssertionError('reentered incident chart')
    monkeypatch.setattr(grid.geom,'cold',forbidden)
    monkeypatch.setattr(m,'metric',forbidden)
    translation=np.array([.64,-.28,1.015])
    u=s._replace(X=s.X+translation,A=s.A+translation)
    a=sm.evaluate(m,s,sample,0.)
    b=sm.evaluate(m,u,sample,12.)
    assert b.report['metric_power'] is None
    np.testing.assert_allclose(a.velocity,b.velocity,atol=2.e-11)
    np.testing.assert_allclose(a.force,b.force,atol=4.e-7)
    reflected=np.array([-1.,1.,1.])
    with pytest.raises(ArithmeticError,match='folded'):
        sm.evaluate(m,u._replace(X=u.X*reflected,A=u.A*reflected),sample,12.)


@pytest.mark.parametrize('length',[None,.0004])
def test_frozen_atlas_drift_does_not_heat_a_turning_body(length):
    if __package__:from . import impact_stationary_contact as sc
    else:import impact_stationary_contact as sc
    m,s,_=_case()
    # A spatially varying chart velocity, including a change of direction.
    class Mock:
        def jet(self,chart,x):
            J=np.broadcast_to(np.eye(4),x.shape[:-1]+(4,4)).copy()
            J[...,1,0]=.04*np.cos(4400.*x[...,2])
            J[...,2,0]=.01*np.sin(5300.*x[...,2])
            return J,None
    frame=Mock()
    z=s.X+.023
    a=s.A+.023
    s=s._replace(X=z,A=a)
    V=sm.wave_reference(frame,0,0.,s,None,None)
    Q=sm._gradient(m,z,a)
    J=frame.jet(0,z)[0]
    G=J.swapaxes(-1,-2)@np.diag([-1.,1.,1.,1.])@J
    omega=np.array([.013,-.022,.024])
    def rigid(x):return np.array([.03,-.01,.05])+np.cross(omega,x)
    def hot(ripple=0.):
        v=V+rigid(z)
        v[...,0]+=ripple*(-1.)**np.arange(m.mesh.layers)
        P=sm.mat.evaluate(G,Q,v,m.w,m.c,m.sgn).p
        c=z[...,0,:]
        def stream(x):
            return sm.mat.evaluate(G[...,0,:,:],Q[...,0,:,:],v[...,0,:]+np.cross(omega,x-c),m.w[...,0],m.c[...,0,:],m.sgn[...,0]).p
        pa,pb=stream(a),stream(c+(c-a)/3.)
        pi=.25*(pa-pb)
        P[...,0,:]=pb+pi
        return s._replace(P=P,pi=pi)
    uncorrected=sc.wave(m,1.e-6,hot(),G,Q,.25,length=length)[1]
    assert min(uncorrected['heat_added'])>0.
    quiet=sc.wave(m,1.e-6,hot(),G,Q,.25,length=length,bias=V)[1]
    assert max(quiet['heat_added'])==0.
    wave=sc.wave(m,1.e-6,hot(.01),G,Q,.25,length=length,bias=V)[1]
    assert min(wave['heat_added'])>0.
    assert wave['energy_error']<1.e-24 and wave['momentum_error']<1.e-23
