"""Periodic projection at synchronized v6 knots, including compressed restarts."""
import json

import numpy as np

import adaptive
import control
import production
from adaptive_io import ArchiveReader, load_checkpoint
from solver import Config


def _diagnostics(root, first, last, due):
    path = root / f'segment_{first:012d}' / 'steps.jsonl'
    rows = [json.loads(line) for line in path.read_text(encoding='utf8').splitlines()]
    assert [r['step'] for r in rows] == list(range(first, last + 1))
    d = {r['step']: r['diagnostics'] for r in rows}
    assert [j for j in d if 'projection' in d[j]] == due
    for j in due:
        assert d[j]['subcycle_midpoint'] is False
        report = d[j]['projection']
        before, after = (report[k]['norm'] for k in ('before', 'after'))
        assert np.isfinite(before) and before > 0.
        assert 0. <= after <= before
    assert not list(root.rglob('*.part'))
    return d


def _check_knot(reader, j):
    # The preceding interval and the following one must use exactly the
    # same new value and d/dtau, even at a restart or compression boundary.
    point = [.13, -.08, .05]
    left, t, right = reader.knots[j-1:j+2]
    jet = reader.at(t, point)
    for side in (left, right):
        near = reader.at(np.nextafter(t, side), point)
        np.testing.assert_allclose(near, jet, atol=1.e-12, rtol=1.e-12)
    a, v = reader.at(left, point)[:2]
    b, w = jet[:2]
    dt = t - left
    mid = reader.at((t + left)/2., point)
    np.testing.assert_allclose(mid[0], .5*(a+b) + dt*(v-w)/8., atol=1.e-13, rtol=1.e-12)
    np.testing.assert_allclose(mid[1], 1.5*(b-a)/dt - .25*(v+w), atol=1.e-12, rtol=1.e-12)


def test_projected_v6_restart_and_hermite(tmp_path, monkeypatch):
    # Keep a real two-rate region. Step 3 would be an interpolated midpoint
    # without the projection barrier and is neither a check nor a checkpoint.
    c = Config(sx=32, sy=32, nz=12, dt=.0056, pad=3., radius_m=2., a_m=.3, amp=.001)
    p = adaptive.Policy(epoch=16)
    monkeypatch.setattr(control, 'choose_dt', lambda dt, *args: .973*dt)
    opts = dict(check_every=8, checkpoint_every=4, window=4, raw=False, tol=1.e-8)
    run, replay, tail, off = (tmp_path / name for name in ('run', 'replay', 'tail', 'off'))
    production.evolve(c, p, run, 6, rim_planes=0, project_every=3, **opts)
    d = _diagnostics(run, 0, 6, [3, 6])
    assert d[1]['subcycle_midpoint'] is True
    step, info, end = load_checkpoint(run)
    assert step == 6 and info['restart_phase'] == 'synchronized'
    assert info['projection']['every'] == 3

    # A resume from step 4 inherits the absolute cadence, not 4 + 3.
    saved = run / 'checkpoint_000000000004.npz'
    production.evolve(c, p, replay, 2, restart=load_checkpoint(saved), **opts)
    _diagnostics(replay, 4, 6, [6])
    _, repeated, state = load_checkpoint(replay)
    assert repeated['projection']['every'] == 3
    assert repeated['times'] == info['times'][4:]
    for key in end:
        np.testing.assert_allclose(state[key], end[key], atol=2.e-13, rtol=1.e-11)

    # Step 6 already contains the projected data. The restart must not
    # project them again or change the left trace of the saved spacetime.
    production.evolve(c, p, tail, 1, restart=load_checkpoint(run), **opts)
    _diagnostics(tail, 6, 7, [])
    with ArchiveReader([run, tail]) as reader:
        assert reader.last == 7 and np.all(np.diff(reader.knots) > 0.)
        assert np.ptp(np.diff(reader.knots)) > 0.
        for j in (3, 6):
            _check_knot(reader, j)
        error = np.abs(reader.frame(6) - end['metric'])
        assert error[:10].max() <= opts['tol']
        assert error[10:].max() <= 100*opts['tol']

    production.evolve(c, p, off, 2, restart=load_checkpoint(saved), project_every=0, **opts)
    _diagnostics(off, 4, 6, [])


def test_first_epoch_keeps_static_vacuum(tmp_path):
    # A coarse elliptic solve all the way to the static guard produced
    # a false edge stop at step 41. Keep the original guard and threshold.
    c=Config(sx=16,sy=16,nz=12,dt=.0056,amp=.008,radius_m=2.,a_m=.3)
    p=adaptive.Policy(epoch=128)
    result=production.evolve(c,p,tmp_path,128,rim_planes=0,project_every=16,
                             check_every=32,checkpoint_every=32,window=4,
                             raw=False,tol=1.e-8,warn_surface=True)
    assert result['last']==128 and result['event'] is None
    assert result['max_guard']<p.edge_tol
    rows=_diagnostics(tmp_path,0,128,list(range(16,129,16)))
    assert 'constraint_rms' not in rows[16] and 'constraint_rms' in rows[32]
    assert rows[128]['projection']['status']=='applied'
