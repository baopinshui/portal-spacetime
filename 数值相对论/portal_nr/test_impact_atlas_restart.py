import numpy as np
import pytest
if __package__:
    from . import impact_atlas_restart as ar
else:
    import impact_atlas_restart as ar


def case(t,matched=True):
    a=ar.tr.Atlas()
    if matched:
        m=ar.solver.Mesh(.003,7,.0003,7,25,.006,0.,.010,True,'sbp',.025,4,
                         np.deg2rad(8.),radial_scale=1.3,radial_power=.85,
                         wall_spacing=.0003,surface_quadrature=True)
    else:
        m=ar.solver.Mesh(.003,6,.0003,5,16,.006,0.,.014,True,wall=3,surface_quadrature=True)
    return ar.solver.Collision(a.throat,m,t=t,compatible=True,bonds=True,
                commuting=True,mixed=True,analytic=True)


def test_zero_and_invalid_packets():
    c=case(-.00003)
    banks=ar.split(c)
    r=ar.join(banks)
    for field in (*r.state,r.face):
        assert not field.any()
    assert not any(x.any() for x in r.evaluate()[0])
    with pytest.raises(ValueError):
        ar.join({1:banks[1]})
    banks[1].data.streams.weight[0]*=2.
    with pytest.raises(ValueError,match='quadrature'):
        ar.join(banks)


def test_two_more_steps():
    c=case(0.)
    c.trace_monitor=True
    c.advance(.000002)
    banks=ar.split(c)
    r=ar.join(banks)
    assert c.state[4].any() and c.state[5].any() and c.state[-1].any()
    for clock in (.000004,.000006):
        for m in (c,r):
            m.advance(clock)
            assert m.t==clock
        assert c.report()['contacts']==r.report()['contacts']
        for x,y in zip((*c.state,c.face,*c.last_source),(*r.state,r.face,*r.last_source)):
            np.testing.assert_allclose(x,y,rtol=1.e-10,atol=5.e-13)
    banks[1].dp[0,0]+=1.e-3
    with pytest.raises(ValueError,match='momenta'):
        ar.join(banks)


def test_invalid_surface_before_and_after_exchange():
    # A 30 degree, three-row wall fails before any exchange. Routing must
    # preserve the failure, including a timelike end-to-end chord.
    c=case(0.,matched=False)
    c.trace_monitor=True
    c.advance(.000002)
    for m in (c,ar.join(ar.split(c))):
        m.advance(.000004)
        with pytest.raises(ArithmeticError,match='non-timelike instantaneous contact'):
            m.report()
