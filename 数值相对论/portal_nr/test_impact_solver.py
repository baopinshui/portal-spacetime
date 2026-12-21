"""Coupled CUDA/CPU tests with the field transfer selected by launch_pair."""
import numpy as np
import pytest
if __package__:
    from . import impact_solver as physics,launch_pair as launch,impact_constraint as audit
else:
    import impact_solver as physics,launch_pair as launch,impact_constraint as audit


def small(t=0.):
    return launch.make(physics.Pair(),physics.Mesh(positive=5,negative=3,layers=5),t,.0001)


def test_balanced_approach_and_resumed_collision(tmp_path):
    c=small(-.00005)
    c.advance(.0001)
    assert c.t==0. and not any(a.any() for a in c.state)
    assert not c.evaluate()[1].any()
    assert c.report()['velocity']==c.report()['g']==0.
    c.advance(.0001,dt_max=.00004)
    live=c.report()
    assert live['g']>0. and live['velocity']>0. and min(live['contacts'])>0
    assert live['zforce'][0]<0.<live['zforce'][1]
    assert live['relative_contact_force']<5.e-10 and live['gap']>=-1.e-13
    G=audit.report(c)
    p=tmp_path/'state.npz'
    c.save(p)
    r=physics.Collision.load(p)
    assert c.config==r.config
    assert r.report()==live
    assert G==audit.report(r)
    assert c.advance(.0001)==r.advance(.0001)
    for a,b in zip((*c.state,c.face),(*r.state,r.face)):
        np.testing.assert_array_equal(a,b)


def test_two_way_and_stage_cache():
    c=small(-.0001)
    flow,face,_=c.evaluate()
    original=c.last_source[1].copy()
    trial=tuple(a.copy() for a in c.state)
    # A nonuniform lapse is enough to exercise gravitational acceleration
    # of both phases. This synthetic pulse is not part of the physical run.
    X,Y,Z=np.moveaxis(c.xyz,-1,0)
    trial[0][...,0,0]=1.e-6*np.exp(-((Y-1.744)**2+X*X+Z*Z)/.0002)
    changed,_,stats=c.rhs(c.t,trial,face)
    assert min(np.max(abs(changed[3][j])) for j in (0,1))>1.e-8
    assert stats['g']>0.
    np.testing.assert_array_equal(c.last_source[1],original)
    assert not any(a.any() for a in c.state)
    trial=tuple(a.copy() for a in c.state)
    trial[3][0,1,2,3,2,1]=1.e-5
    changed,_,stats=c.rhs(c.t,trial,face)
    assert stats['stress_change']>0. and np.max(abs(changed[1]))>0.
    assert not changed[2][1].any()
    assert not any(a.any() for a in flow)


def test_trace_clock_uses_the_metric():
    c=small()
    dt=1.e-5
    old=np.zeros_like(c.face)
    # A slow coordinate speed can be spacelike. Negative g00 gives
    # alpha=0.4 here, whereas the incident branches move with |v|=0.5.
    c.state[0][...,0,0]=.84
    chord,speed,ds=launch.trace_clock(c,c.state[:2],old,old,dt)
    assert chord==pytest.approx(.5) and speed>1. and ds<0.


def test_branch_jump_does_not_advance_state(monkeypatch):
    c=small()
    dt=1.e-6
    k,face,stats=c.evaluate()
    jumped=face.copy()
    jumped[0,0,0,0,2]=dt
    initial=c.state
    monkeypatch.setattr(c,'rhs',lambda *a:(k,jumped,stats))
    with pytest.raises(ArithmeticError,match='non-timelike contact predictor'):
        c.advance(dt)
    assert c.t==0. and c.step==0 and c.state is initial and not c.face.any()
