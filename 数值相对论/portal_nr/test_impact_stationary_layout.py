"""Lightweight coverage checks for the optional fitted contact sectors."""
import json
import numpy as np
import pytest

if __package__:
    from . import impact_stationary_layout as layout
else:
    import impact_stationary_layout as layout


@pytest.mark.parametrize('macro',[False,True])
def test_common_clock_and_fitted_support(macro):
    clock,boxes,r=layout.plan(macro=macro)
    assert r['s']==0.
    assert min(r['transport_margin'],r['exterior_clock_bound'],r['exterior_shoulder_margin'])>0.
    assert r['central']['high'][1]<clock.inner<clock.outer<r['outer']['origin'][1]
    assert r['central']['high'][2]<r['core']
    assert r['central']['isolation']>0.
    assert r['central']['y_usable']>r['central']['symmetric_y']
    for _,mesh,_,detail in boxes:
        assert mesh.normal_inertia and mesh.integrate_weight
        assert detail['donor_margin']>=3.
        assert detail['cold_cut_s']>0.
        assert np.prod(mesh.shape)==detail['phase_cells']
    json.dumps(r,allow_nan=False)


def test_macro_changes_cost_without_changing_first_impact_offsets():
    _,fine,a=layout.plan()
    _,coarse,b=layout.plan(macro=True)
    assert b['contact_host_estimate']<a['contact_host_estimate']
    for f,c in zip(fine,coarse):
        _,mf,kf,bf=f
        _,mc,kc,bc=c
        assert kf==kc and bc['phase_cells']<bf['phase_cells']
        assert mf.stagger*(mf.tangent or mf.pitch)==pytest.approx(
            mc.stagger*(mc.tangent or mc.pitch))
    with pytest.raises(ValueError):layout.plan(width=.15)
