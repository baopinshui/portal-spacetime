"""Independent full-curvature and variational matter checks in the local chart."""
import json
import numpy as np
import pytest

if __package__:
    from .impact_solver import Collision
    from .impact_constraint import report,momentum_balance
else:
    from impact_solver import Collision
    from impact_constraint import report,momentum_balance


def test_cold_seams_do_not_hide_a_real_source_error(monkeypatch):
    c=Collision()
    d=report(c)
    assert d['all']['raw']['peak']==pytest.approx(c.report()['constraint_raw_max'],rel=1.e-12)
    assert d['interface_squared_fraction']>.5
    assert d['all']['analytic']['peak']<1.e-12
    assert d['all']['analytic']['over_change'] is None
    assert d['interface']['count']+d['smooth']['count']==d['all']['count']
    density,rate=momentum_balance(c)
    assert abs(density).max()<1.e-13 and abs(rate).max()<1.e-11
    original=c.source
    # Change an individual mixed momentum constraint on a flat cell.
    tip=np.array([0.,np.sqrt(c.pair.R**2-(c.pair.b/2)**2),0.])
    i,j,k=np.rint((tip-c.origin)/c.mesh.dx).astype(int)
    def corrupted(*args):
        T,change=original(*args)
        for a in (T,change):
            a[i,j,k,0,3]+=1.e-3
            a[i,j,k,3,0]+=1.e-3
        return T,change
    monkeypatch.setattr(c,'source',corrupted)
    check=report(c,direct=True)
    assert check['all']['analytic']['component_peak'][3]==pytest.approx(1.e-3)
    assert check['contact']['analytic']['over_change']==pytest.approx(1.)


@pytest.mark.parametrize('mode',[{},dict(conservative=True),dict(compatible=True)])
def test_loaded_force_and_raw_constraint(mode):
    c=Collision(**mode)
    c.advance(.00005)
    d=report(c)
    json.dumps(d,allow_nan=False)
    s=c.report()
    assert d['all']['raw']['peak']==pytest.approx(s['constraint_raw_max'],rel=1.e-12)
    assert d['stress_change_max']==pytest.approx(s['stress_change'],rel=1.e-10)
    assert d['contact']['analytic']['peak']>0.
    assert d['contact']['change_rms']>0.
    density,rate=momentum_balance(c)
    assert abs(density).max()>0. and abs(rate).max()>0.
    if mode:
        direct=report(c,direct=True)
        assert d['source_kind']=='conserved' and direct['source_kind']=='direct'
        assert direct['all']['analytic']['rms']>d['all']['analytic']['rms']
