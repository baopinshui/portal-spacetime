import json
import numpy as np
import pytest
if __package__:
    from . import impact_continue as ac,impact_work as work
    from .test_impact_dynamic import central
    from . import impact_event_review as review
else:
    import impact_continue as ac,impact_work as work
    from test_impact_dynamic import central
    import impact_event_review as review


def test_window_crossing(tmp_path):
    root=tmp_path/'run'
    c=central()
    work.Work(c)
    row=ac.segments(c,2.e-6,root,span=2.e-6,steps=1,dt_max=1.e-6)
    assert row['step']==row['segment']==2 and min(row['events'])>0
    assert row['ray_handoff']['derivative']==0.
    a=ac.Sequence(root)
    r=ac.impact_audit.audit(a,steps=7,start=[0.,.005,-1.e-6])
    assert r['time_continuity']['frequency_jump']<2.e-14
    assert max(r['max_null_defect'])<1.e-11
    events=[e for p in sorted(root.glob('*/steps.jsonl')) for l in p.read_text().splitlines()
            for e in json.loads(l)['advance']['event_log']]
    assert all(e[0]>=0. for e in events)
    measured=review.history(*sorted(root.glob('part_*')))
    result=review.cumulative(measured,2.e-6)
    assert result['unresolved_width']==0.
    np.testing.assert_allclose(result['left'],row['impulse_per_domain'],atol=1.e-22)
    np.testing.assert_allclose([sum(e[2] for e in events if e[1]==j) for j in range(2)],
                               row['impulse_per_domain'],atol=1.e-22)
    final=ac.launch_pair.solver.Collision.load(root/row['resume'])
    w=work.Work(final,history=root/row['resume'])
    d,g=ac.extend(final,.000012)
    assert g['expanded'] and g['phase_momentum_change']<1.e-17
    np.testing.assert_array_equal(d.work_audit.absolute,w.absolute)
    assert d.t==a.t[-1]


def test_reject_jump():
    field=np.zeros((2,5,5,5,4,4))
    a,b=(ac.impact_audit.Archive([0.,0.,0.],.01,[j,j+1],field.copy(),field.copy()) for j in range(2))
    b.gt[0,1,2,3,1,1]=1.e-14
    with pytest.raises(ArithmeticError):ac.handoff(a,b)


def test_instantaneous_impact_clock():
    rows=[dict(state=dict(t=0.)),dict(state=dict(t=.2),advance=dict(
          dt=.2,impact_events=[2,1],impulse=[-1.,2.],
          event_log=[[.04,0,-1.],[.08,0,0.],[.12,1,2.]]))]
    assert review.cumulative(rows,.1)['left']==[-1.,0.]
    with pytest.raises(ValueError):review.cumulative(rows,-.001)
    del rows[1]['advance']['event_log']
    q=review.cumulative(rows,.1)
    assert q['unresolved_width']==.2 and q['left']==[0.,0.] and q['right']==[-1.,2.]
