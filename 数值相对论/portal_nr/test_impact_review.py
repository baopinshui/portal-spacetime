import json
import numpy as np
import pytest
if __package__:
    from . import impact_review as r
else:
    import impact_review as r


def quadratic(points,factor=1.):
    t=np.asarray(points)
    s=factor*np.array([-1.,2.])
    return t,(1.+t[:,None]**2)*s,(t[:,None]+t[:,None]**3/3.)*s


def test_force_on_nonmatching_clocks():
    a=quadratic([0.,.25,.5,1.])
    b=quadratic([0.,.1,.6,.91,1.])
    change=r.history_change(a,b)
    assert max(change['force_l2_over_second'])<2.e-14
    assert min(change['constant_force_control'])>.01
    change=r.history_change(a,quadratic(b[0],.4))
    np.testing.assert_allclose(change['force_l2_over_second'],1.5)
    np.testing.assert_allclose(change['signed_force_l2_over_second'],1.5)
    np.testing.assert_allclose(change['signed_impulse_ratio'],.4)
    np.testing.assert_allclose(change['terminal_force_ratio'],.4)
    with pytest.raises(ValueError):
        r.history_change(a,quadratic([0.,.5]))


def test_exact_phase_cancellation():
    t,f,J=quadratic([0.,.3,.8,1.])
    f[:,1]=-f[:,0]
    J[:,1]=-J[:,0]
    swap=r.history_change((t,f,J),(t,f,J))
    assert swap['signed_impulse_ratio'] is None and swap['signed_force_l2_over_second'] is None


def test_two_equal_impulses_can_have_different_forces():
    t,f,J=quadratic([0.,.4,1.])
    mean=J[-1]
    change=r.history_change((t,f,J),(t,np.broadcast_to(mean,f.shape),t[:,None]*mean))
    np.testing.assert_allclose(change['force_l2_over_second'],1./np.sqrt(20.))


def test_missing_steps_are_rejected(tmp_path):
    case=dict(start=0.,end=1.,impulse_per_domain=[-1.,2.])
    (tmp_path/'initial.json').write_text(json.dumps(dict(t=0.,zforce=[0.,0.])))
    row=dict(state=dict(t=1.,zforce=[-1.,2.]),advance=dict(impulse=[-.5,1.]))
    (tmp_path/'steps.jsonl').write_text(json.dumps(row))
    with pytest.raises(ValueError):
        r._history(tmp_path,case)
