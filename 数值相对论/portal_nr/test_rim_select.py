"""CPU-only collar refinement tests."""
import json
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from .rim_select import select
else:
    from rim_select import select


def fixture(nx=24, ny=26, nz=8):
    refs, axes = [], []
    for n in (nx, ny):
        h = np.pi/n
        ref = (np.arange(n+1)-n*.5)*h
        tail = ref[-1]+h*np.r_[1:7, 7.25, 9.]
        refs.append(ref)
        axes.append(np.r_[-tail[::-1], ref, tail])
    q = SimpleNamespace(rx=refs[0], ry=refs[1], dx=np.pi/nx, dy=np.pi/ny,
                        body=(nx+1, ny+1, nz))
    m = np.zeros((6, 2, *q.body))
    return q, tuple(axes), dict(axes_xy=[a.tolist() for a in axes]), m


def check_nested(q, axes, new, r):
    json.dumps(r, allow_nan=False)
    assert sum(r['total']) <= r['cap']
    for n, (a, b, h) in enumerate(zip(axes, new, (q.dx, q.dy))):
        np.testing.assert_array_equal(b[np.searchsorted(b, a)], a)
        np.testing.assert_allclose(b, -b[::-1], rtol=0., atol=1.e-14)
        np.testing.assert_array_equal(a[:5], b[:5])
        np.testing.assert_array_equal(a[-5:], b[-5:])
        assert np.min(np.diff(b)/h) >= .5-1.e-12
        assert r['added'][n] == len(b)-len(a)


def test_no_state_and_equilibrium():
    q, a, old, m = fixture()
    new, r = select(q, a, None, None, None, 12)
    assert r['reason'] == 'no state'
    check_nested(q, a, new, r)
    # An ALE reparametrization with zero displacement is still equilibrium.
    old['ale_axes'] = [(x+.23*np.sin(2*x)).tolist() for x in (q.rx, q.ry)]
    new, r = select(q, a, old, None, m, 12)
    assert r['reason'] == 'below threshold'
    assert r['added'] == [0, 0]
    check_nested(q, a, new, r)


@pytest.mark.parametrize('axis,phase', [(0, 0), (1, 1)])
def test_contraction_selects_current_location_and_reuses_budget(axis, phase):
    q, a, old, m = fixture()
    # Detect a local feature even when only one phase and one angle see it.
    shift = np.zeros_like((q.rx, q.ry)[axis])
    shift[5:8] = np.array([.9, 0., -.9])*(q.dx, q.dy)[axis]
    m[axis, phase, :, :, 3] = shift[:, None] if axis == 0 else shift[None, :]
    first, r = select(q, a, old, None, m, 6)
    check_nested(q, a, first, r)
    assert r['added'][axis] == 6 and r['added'][1-axis] == 0
    second, s = select(q, first, old, None, m, 6)
    assert s['previous'] == r['total'] and s['added'] == [0, 0]
    check_nested(q, first, second, s)
    more, t = select(q, first, old, None, m, 12)
    assert t['previous'] == r['total']
    check_nested(q, first, more, t)


def test_ale_face_moves_into_guard():
    q, a, old, m = fixture()
    old['ale_axes'] = [q.rx.tolist(), (q.ry+.06*np.sin(2*q.ry)).tolist()]
    m[1, 1] = 2.3*q.dy
    new, r = select(q, a, old, None, m, 2)
    check_nested(q, a, new, r)
    inserted = np.setdiff1d(new[1], a[1])
    # The upper face has moved outside the original material rectangle.
    assert np.any(abs(inserted-(q.ry[-1]+2.5*q.dy)) < 1.e-14)
    assert r['added'] == [0, 2]


def test_field_cannot_exhaust_budget_before_severe_contraction():
    q, a, old, m = fixture()
    frame = np.zeros((20, *map(len, a), q.body[-1]))
    frame[0, 1::2] = 1.  # intense curvature in x across the entire strip
    first, r = select(q, a, old, frame, m, 8)
    assert 0 < r['added'][0] < 8 and r['added'][1] == 0
    m[1, 1, 8, 9, 4] = .38*q.dy
    m[1, 1, 8, 10, 4] = -.38*q.dy
    new, s = select(q, a, old, frame, m, 2)
    check_nested(q, a, new, s)
    assert s['added'] == [0, 2]
    assert np.any(np.isclose(new[1], .5*(q.ry[9]+q.ry[10])))
    old['axes_xy'] = first
    last, r = select(q, first, old, None, m, 8)
    assert r['added'][1] > 0
    check_nested(q, first, last, r)


def test_rigid_rotation_is_not_compression():
    q, a, old, m = fixture()
    x, y = q.rx[:, None, None], q.ry[None, :, None]
    m[0, 0] = -y-x
    m[1, 0] = x-y
    _, r = select(q, a, old, None, m, 12)
    for diag in r['axes']:
        assert diag['min_stretch'] == pytest.approx(1.)
        assert diag['max_stretch_jump'] < 1.e-12


def test_extending_guard_keeps_earlier_additions_and_refines_different_axis():
    q, a, old, m = fixture()
    m[1, 0] = -.7*q.ry[:, None]
    first, r = select(q, a, old, None, m, 4)
    assert r['added'] == [0, 4]
    old['axes_xy'] = first
    grown = tuple(np.r_[-v[-1]-1., v, v[-1]+1.] for v in first)
    frame = np.zeros((20, *map(len, first), q.body[-1]))
    frame[10, len(first[0])//2, len(first[1])//2, -1] = 1.
    m.fill(0.)
    new, r = select(q, grown, old, frame, m, 8)
    check_nested(q, grown, new, r)
    assert r['previous'] == [0, 4]
    assert r['added'][0] > 0


def test_linear_field_on_split_grid_and_strain_jumps():
    q, a, old, m = fixture()
    m[0, 1, 5:] = .5*q.dx
    # Stretch jump triggers even without compression or large face motion.
    first, r = select(q, a, old, None, m, 8)
    assert r['added'][0] > 0 and r['axes'][0]['max_stretch_jump'] > .2
    old['axes_xy'] = first
    frame = np.zeros((20, *map(len, first), q.body[-1]))
    frame[3] = first[0][:, None, None]+2.*first[1][:, None]
    new, r = select(q, first, old, frame, None, 24)
    check_nested(q, first, new, r)
    assert r['added'] == [0, 0]


def test_symmetric_center_singleton_and_invalid_input():
    q, a, old, m = fixture(25, 26)
    m[0, 1, 12] = .46*q.dx
    m[0, 1, 13] = -.46*q.dx
    new, r = select(q, a, old, None, m, 1)
    assert r['added'] == [1, 0] and 0. in new[0]
    check_nested(q, a, new, r)
    with pytest.raises(ValueError, match='negative'):
        select(q, a, old, None, m, -1)
    m[0, 0, 3, 3, 3] = np.nan
    with pytest.raises(ValueError, match='degenerate'):
        select(q, a, old, None, m, 8)
