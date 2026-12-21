"""Frozen-normal impact, checked independently with the 4D stress tensor."""
import math
from math import pi
import numpy as np
import pytest

if __package__:
    from . import impact_wave as wave
else:
    import impact_wave as wave


def _uniform_jump_counterexample(v=.5,A=3.,B=3.,w=1.,sigma=1):
    """Symmetric incoming speeds +-v. Compare two incompatible cold jumps.

    The left shock travels at -D. Proper density n is 1 in front of it
    and n>1 in the stopped region. Raw pressures and defects carry sigma*w.
    The missing specific energy is returned as a diagnostic only.
    """
    g=wave._validate(v,A,B,w,sigma)
    H=2.*A+6.
    eta=math.atanh(v)
    c0=math.sqrt(2.*A/H)
    r=A/H
    # The unique positive root of D^3+(1-r)v D^2-2r D-r v=0.
    t=(1.-r)*v/3.
    p=2.*r+3.*t*t
    f=r*v-2.*t*(t*t+r)
    D=2.*math.sqrt(p/3.)*math.cos(math.acos(f/(2.*(p/3.)**1.5))/3.)-t
    gm1=(g*v)**2/(g+1.)
    dn=gm1+g*v/D
    n=1.+dn
    pressure=A*dn*(2.+dn)+A-B
    # Factor the cubic deficit to avoid cancellation as v -> 0.
    ge=1.+A*dn*dn/(n*H)
    eps=6.*A*dn**3/(A*dn*(2.+dn)+n*H*(g+ge))
    x=H*gm1/A
    dne=.5*x+math.sqrt(x+.25*x*x)
    De=g*v/(dne-gm1)
    missing_pressure=6.*A*dne**3/(H*(dne-gm1))
    # Left-family simple wave. The stopped edge overtakes the incident edge.
    n_simple=(3./A)*math.sinh(math.asinh(math.sqrt(A/3.))+.5*eta)**2
    signed=sigma*w
    return dict(incoming=v,sigma=sigma,w=w,A=A,B=B,sound_speed=c0,
        label_and_momentum=dict(n=n,D=D,pressure=signed*pressure,
            missing_energy_per_label=signed*eps,missing_flux=signed*D*n*eps),
        label_and_energy=dict(n=1.+dne,D=De,excess_momentum_flux=signed*missing_pressure),
        simple_wave=dict(n=n_simple,lambda_incident=(v-c0)/(1-v*c0),
                         lambda_stopped=-math.sqrt(A*n_simple/(A*n_simple+3.))))


def stress(n,v,A,B,w,sigma,extra=0.):
    # Full field action, compressed along first axis. extra is a hypothetical
    # comoving energy per unit reference measure, absent from the base law.
    g=np.sqrt(1.-v*v)**-1
    G=np.diag([-1.,1.,1.,1.])
    F=np.array([[-g*n*v,g*n,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]])
    b=F@G@F.T
    J=np.linalg.det(b)**.5
    C=np.diag([2*A-3,B,B])
    h=.5*np.trace(C@b)+(6+extra)*J+1.5*J**2
    K=C+((6+extra)*J+3*J**2)*np.linalg.inv(b)
    return sigma*w*(G@F.T@K@F@G-h*G)


@pytest.mark.parametrize("sign",[-1,1])
@pytest.mark.parametrize("v",[.02,.5,.8])
def test_fluxes(sign,v):
    cfg=wave.surface(.9*pi/2,pi/2,sign)
    raw=_uniform_jump_counterexample(v=v,**cfg)
    T0=stress(1.,v,**cfg)
    gamma=(1-v*v)**-.5
    for kind in ("label_and_momentum","label_and_energy"):
        jump=raw[kind]
        n,D=jump["n"],jump["D"]
        assert 0.<D<1. and n>1.
        assert abs((D+v)*gamma-D*n)<1.e-12
        T1=stress(n,0.,**cfg)
        residual=(T0-T1)@np.array([D,1.,0.,0.])
        if kind=="label_and_momentum":
            assert sign*jump["pressure"]>0.
            assert sign*jump["missing_flux"]>0.
            np.testing.assert_allclose(residual,[jump["missing_flux"],0.,0.,0.],atol=2.e-13)
            # Changing the law can close this artificial uniform jump only.
            delta=jump["missing_energy_per_label"]/(cfg["w"]*sign)
            hot=stress(n,0.,**cfg,extra=delta)
            np.testing.assert_allclose((T0-hot)@np.array([D,1.,0.,0.]),0.,atol=2.e-13)
        else:
            np.testing.assert_allclose(residual,[0.,-jump["excess_momentum_flux"],0.,0.],
                                       atol=2.e-13)
    assert raw["simple_wave"]["lambda_incident"]>raw["simple_wave"]["lambda_stopped"]


def test_surface_limits():
    p=wave.surface(pi/2,0.,1)
    assert p["A"]==3. and p["B"]==3. and p["w"]>0.
    for s in (-1,1):
        assert wave.surface(pi/2,pi/2,s)["w"]==0.
    with pytest.raises(ValueError):_uniform_jump_counterexample(w=0.)
    with pytest.raises(ValueError):wave.chain(A=2.,B=3.)
    assert abs(_uniform_jump_counterexample(v=1.e-10)["label_and_momentum"]["D"]-2**-.5)<1.e-9


def test_loaded_layers_are_free_to_rebound():
    # Same local incoming velocity as the rejected uniform cold jump.
    # Count fixed reference labels, integrate the actual momenta and
    # Hamiltonians independently, and check the left contact impulse.
    n=32
    r=wave.chain(v=.8,cells=n,duration=.125,steps_per_cell=96,sweeps=18,profile=True)
    q,u=np.array(r['stretch']),np.array(r['u'])
    assert q.shape==u.shape==(n,) and q.min()>0.
    assert np.min(u[-6:])<-.1 and np.max(u[-6:])>.1
    assert np.ptp(q[-6:])>.05
    p=(6./q+6./np.sqrt(1.-u*u))*u
    H=3.*(1.+u*u)/q+6./np.sqrt(1.-u*u)+3.*q
    assert abs(H.mean()-20.)<2.e-13
    assert abs((p-16.).mean()-r['left_impulse'])<2.e-13
    assert r['peak_abs_energy_error']<2.e-13


def test_discrete_gradient():
    rng=np.random.default_rng(87)
    q,q1=rng.uniform(.2,1.5,(2,200))
    u,u1=rng.uniform(-.8,.8,(2,200))
    A,B=2.9,3.1
    p,h,_=wave._state(q,u,A,B)
    p1,h1,_=wave._state(q1,u1,A,B)
    U,P,_=wave._discrete_gradient(q,u,q1,u1,A,B)
    np.testing.assert_allclose(h1-h,U*(p1-p)-P*(q1-q),atol=2.e-14)
    # Local time reversibility, unlike an inelastic momentum projection.
    q,u=np.full(16,np.sqrt(.75)),np.full(16,.5)
    a,b,_c,_d=wave._step(q,u,3.,3.,1/32,14)
    e,f,_g,_h=wave._step(a,-b,3.,3.,1/32,14)
    np.testing.assert_allclose(e,q,atol=2.e-14,rtol=0.)
    np.testing.assert_allclose(f,-u,atol=2.e-14,rtol=0.)


def test_chains():
    for s in (-1,1):
        out=wave.chain(cells=32,profile=True,**wave.surface(.9*pi/2,pi/2,s))
        assert out["minimum_stretch"]>0. and out["max_abs_v"]<1.
        assert out["min_normalized_pressure"]>0.
        assert s*out["left_impulse"]<0.
        assert np.all(np.diff(out["left_faces"]+[0.])>0.)
        assert out["peak_abs_energy_error"]<1.e-13
        assert abs(out["impulse_error"])<1.e-13
        # Fluxes need to balance within each phase separately.
        assert abs(out["mean_pressure"]*out["duration"]+out["left_impulse"])<1.e-13
