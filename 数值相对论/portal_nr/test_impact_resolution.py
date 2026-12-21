import numpy as np
import pytest
if __package__:
    from . import impact_resolution as probe
else:
    import impact_resolution as probe


@pytest.mark.parametrize('scheme',['endpoint','sbp'])
def test_normal_pulse(scheme):
    for v in (.5,.8):
        a=probe.normal(v,scheme)
        b=probe.normal(v,scheme,cfl=.08)
        assert all(abs(t['impulse_error'])<2.e-11 and abs(t['far_momentum_change'])<1.e-11
                   for t in a+b)
        pa,pb=([x['mean_pressure'] for x in row] for row in (a,b))
        np.testing.assert_allclose(pa,pb,rtol=.003)
        assert pa[0]<pa[1] and pa[0]<pa[-1]/5.
