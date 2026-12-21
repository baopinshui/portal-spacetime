"""CPU-only common-coordinate constraint measurements on nested meshes."""
import json

import numpy as np
import pytest

if __package__:
    from . import constraints, rim_checks
    from .geometry import L
else:
    import constraints, rim_checks
    from geometry import L


def _case(sx=12, sy=10, refine=False, nz=8):
    def axis(n):
        original = (np.arange(-3, n+4)-.5*n)*(np.pi/n)
        if not refine:
            return original
        # Split a single interval spanning zero or immediately to its right.
        # Add distant points so that index phase from the left is different.
        i = 3+n//2
        return np.r_[original[0]-.4, original[:i+1], .5*(original[i]+original[i+1]),
                     original[i+1:], original[-1]+.4]

    x, y = axis(sx), axis(sy)
    info = dict(axes_xy=[x.tolist(), y.tolist()], D=34.,
                spacing=[.005, np.pi/sx, np.pi/sy, 2*np.pi*34./nz],
                origin=[0., x[0], y[0], 0.])
    f = np.zeros((20, len(x), len(y), nz))
    stress = np.zeros_like(f[:10])
    X, Y = x[:, None, None], y[None, :, None]
    b = L-np.cos(X)
    a = np.cos(X)/b
    p = np.cos(X)*np.cos(Y)/(info['D']+b*np.cos(Y))
    stress[0] = ((abs(X)<=L+1.e-12)&(abs(Y)<=L+1.e-12))*(-a-p+a*p)
    return f, stress, info, x, y


def test_same_definition_as_constraint_check():
    # Exactly three guard nodes make the original interior the common box.
    f, stress, info, x, y = _case(nz=16)
    rng = np.random.default_rng(9012)
    f[:] = rng.normal(scale=.0001, size=f.shape)
    report = rim_checks.common(f, stress, info, stride=1)
    reference = constraints.check(f, stress, info, stride=1)
    for k in ('source_rms', 'constraint_rms', 'constraint_max', 'constraint_over_source',
              'constraint_core_rms', 'constraint_interface_rms', 'gauge_rms',
              'core_samples', 'interface_samples'):
        assert report[k] == pytest.approx(reference[k], abs=1.e-13, rel=1.e-13)
    assert report['samples'] == (len(x)-2)*(len(y)-2)*16
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize('sx,sy', [(12, 10), (11, 11), (12, 11)])
def test_common_anchors_survive_insertion(sx, sy):
    results = []
    for refined in (False, True):
        f, stress, info, x, y = _case(sx, sy, refined)
        assert rim_checks.common(f, stress, info)['constraint_max'] < 1.e-13
        # The central original site and z=0 always belong to the stride.
        i = abs(x+(sx%2)*np.pi/(2*sx)).argmin()
        j = abs(y+(sy%2)*np.pi/(2*sy)).argmin()
        stress[1, i, j, 0] += 2.
        stress[1, i, j, 1] += 50.  # skipped in the periodic direction
        if refined:
            stress[1, i+1, j+1, 0] += 100.  # new midpoint, not a probe
        report = rim_checks.common(f, stress, info)
        assert report['constraint_rms'] == pytest.approx(2./np.sqrt(report['samples']))
        assert report['constraint_core_rms'] == pytest.approx(2./np.sqrt(report['core_samples']))
        assert report['constraint_interface_rms'] < 1.e-13
        results.append(report)
    assert results[1] == pytest.approx(results[0], abs=1.e-13, rel=1.e-13)


def test_actual_stencil_and_signed_averaging():
    f, stress, info, x, y = _case(refine=True)
    # This field vanishes on the old grid, but the refined stencil sees it.
    f[9, np.argmin(abs(x))+1] = .0001
    assert rim_checks.common(f, stress, info)['constraint_core_rms'] > 1.e-5
    f.fill(0.)
    # Alternating signs at neighboring probes cancel after weak averaging.
    stress[1] = np.cos(np.pi*x[:, None, None]/(2*info['spacing'][1]))
    result = rim_checks.common(f, stress, info)
    assert result['constraint_rms'] == pytest.approx(1.)
    assert result['weak_constraint_rms'] < 1.e-13
    assert result['weak_constraint_over_source'] < 1.e-13


def test_reject_missing_original_node():
    f, stress, info, x, y = _case()
    info['axes_xy'][0][np.argmin(abs(x))] += .01
    with pytest.raises(ValueError, match='missing original'):
        rim_checks.common(f, stress, info)


def test_weighted_covers_new_knots():
    f,stress,info,x,y=_case(refine=True)
    stress[1]=1.
    result=rim_checks.weighted(f,stress,info)
    for k in ('original','inserted','all'):
        assert result[k]['constraint_rms']==pytest.approx(1.)
    stress[1,np.argmin(abs(x))+1]+=1.
    result=rim_checks.weighted(f,stress,info)
    assert result['inserted']['constraint_rms']>result['all']['constraint_rms']>1.
    assert result['original']['constraint_rms']==pytest.approx(1.)
