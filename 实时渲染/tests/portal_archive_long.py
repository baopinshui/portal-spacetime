"""Long, non-synchronised null rays in an exactly integrable Bianchi I metric.

No spatial interpolation error: a single spatial point represents the homogeneous
patch. The time interpolant and the (delta g, d_tau delta g) layout are those of
portal_archive_rays.sample. Time and length units are h/c and h.

For ds^2=-dt^2+sum(dx_i^2/C_i), C_i=B(B+alpha_i D), choose a unit s with
sum(s_i^2 alpha_i)=0. With conserved p_i=s_i/B(observer) the null energy is
B/B(observer), and dx_i/dt=s_i(B+alpha_i D). Both integrals are elementary.
The reconstructed metric need not factorise. Integrate its coordinate velocities
using its exact conserved momenta and independently integrate the energy squared
from metric derivatives. No frequency reset at any intermediate time.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import numpy as np
from portal_archive import ROOT, Shard, write
from portal_archive_rays import sample

STEPS, WINDOW = 16384, 32
DT = .0046875
H = .18 / np.pi
DIAG = np.array([4, 7, 9])
ALPHA = np.array([-1., .25, 1.])
OMEGA = np.sqrt([31., 179., 73., 461.])
PHASE = np.array([.27, np.pi/2-.8, np.pi/2+.91, -.2])
AMPLITUDE = np.array([.0016, .0007, .003, .001])
LAGS = np.array([32, 128, 512, 2048, 8192, STEPS])
# Emission and observation both lie strictly within a cell, even at stride 32.
TO = STEPS-.23
TE = STEPS-LAGS+.37


def modes(t, derivative=0):
    """B and D, or their derivatives (+1) / antiderivatives (-1)."""
    t = np.asarray(t)
    w = (AMPLITUDE*OMEGA**derivative *
         np.sin(t[..., None]*OMEGA+PHASE+derivative*np.pi/2))
    baseline = {0: 1., 1: 0., -1: t}[derivative]
    return baseline+w[..., 0]+w[..., 1], w[..., 2]+w[..., 3]


def data():
    t = DT*np.arange(STEPS+1)
    b, d = modes(t)
    db, dd = modes(t, 1)
    c = (b*b)[:, None]+(b*d)[:, None]*ALPHA
    dc = (2*b*db)[:, None]+(db*d+b*dd)[:, None]*ALPHA
    assert c.min() > 0.
    a = np.zeros((STEPS+1, 20))
    a[:, DIAG] = 1/c-1
    a[:, DIAG+10] = -dc/c**2
    return a


def roundtrip(a, tier):
    out = np.empty_like(a)
    e, ed = 10.**-tier, 10.**(2-tier)
    total = midpoints = payload = 0
    counts = np.zeros(3, dtype=int)
    seam = np.zeros(2)
    with TemporaryDirectory() as tmp:
        for i in range(0, STEPS, WINDOW):
            path = Path(tmp)/f'{i}.g4h'
            info = dict(spacing=[DT, 1., 1., 1.], origin=[DT*i, 0., 0., 0.])
            stats = write(path, a[i:i+WINDOW+1, :, None, None, None], info,
                          e=e, ed=ed, nominal=WINDOW)
            with Shard(path) as s:
                block = s.load()[:, :, 0, 0, 0]
                payload += int(s.index[0, 0, 0][1])
            total += stats['bytes']
            counts += stats['modes']
            midpoints += stats['midpoints']
            if i:
                seam = np.maximum(seam, abs(out[i]-block[0]).reshape(2, 10).max(axis=1))
                assert np.array_equal(out[i].view(np.uint64), block[0].view(np.uint64))
            out[i:i+WINDOW+1] = block
    assert counts.tolist() == [0, STEPS//WINDOW, 0]
    return out, dict(seams_checked=STEPS//WINDOW-1, seam_max_g_dg=seam.tolist(),
                     bitwise_seams=True, file_bytes=total, payload_bytes=payload,
                     codec=stats['codec'], modes=counts.tolist(), extra_midpoints=midpoints,
                     tolerance_g_dg=[e, ed])


def hermite(a, stride, ticks):
    """Evaluate the stored spatial g_ii and their time derivatives."""
    f = np.asarray(ticks)/stride
    i = f.astype(int)
    u = (f-i)[..., None]
    dt = stride*DT
    g = a[:, DIAG]
    v = a[:, DIAG+10]
    g0, g1 = g[i], g[i+1]
    v0, v1 = v[i], v[i+1]
    g = 1+g0+u*u*(3-2*u)*(g1-g0)+dt*u*(1-u)*((1-u)*v0-u*v1)
    v = 6*u*(1-u)*(g1-g0)/dt+(1-u)*(1-3*u)*v0+u*(3*u-2)*v1
    assert g.min() > 0.
    return g, v


def check_reader(a):
    """Check the reduction against the actual 3D sampler inside and across windows."""
    ds = np.array([DT, 1., 1., 1.])
    pos = np.array([1.43, 1.17, .37])
    err = np.zeros(2)
    for i in (0, WINDOW, 23*WINDOW, STEPS-WINDOW):
        o = np.array([i*DT, 0., 0., 0.])
        tile = np.broadcast_to(a[i:i+WINDOW+1, :, None, None, None],
                               (WINDOW+1, 20, 4, 4, 4))
        for u in (0., .37, 7.61, WINDOW-.23, WINDOW):
            sampled = sample(tile, ds, o, (i+u)*DT, pos, 0.)
            expected = hermite(a, 1, i+u) if i+u < STEPS else (
                1+a[-1, DIAG], a[-1, DIAG+10])
            actual = sampled[:2, np.arange(1, 4), np.arange(1, 4)]
            err = np.maximum(err, abs(actual-np.stack(expected)).max(axis=1))
    assert max(err) < 1.e-11
    return err.tolist()


def truth():
    # Six inequivalent non-axial directions, not the same vector with signs flipped.
    y = np.array([.05, .18, .32, .49, .63, .78])
    s = np.sqrt(np.stack(((1-.75*y)/2, y, (1-1.25*y)/2), axis=-1))
    np.testing.assert_allclose(s**2 @ ALPHA, 0., atol=3.e-16)
    np.testing.assert_allclose(np.linalg.norm(s, axis=-1), 1., atol=3.e-16)
    b, d = modes(TE*DT)
    bo, do = modes(TO*DT)
    start = s*np.sqrt(1+ALPHA*do/bo)
    covariant = s/bo
    direction = s[None, :, :]*np.sqrt(1+ALPHA*(d/b)[:, None, None])
    freq = np.broadcast_to((b/bo)[:, None], (len(TE), len(s)))
    mb, md = modes(TE*DT, -1)
    mbo, mdo = modes(TO*DT, -1)
    position = s[None, :, :]*((mb-mbo)[:, None, None]+ALPHA*(md-mdo)[:, None, None])
    ruler = (b[:, None]*(b[:, None]+d[:, None]*ALPHA))**-.5
    return start, covariant, ruler, (position, direction, freq)


def integral(values, weights, order, ids):
    # Accumulate continuously across storage boundaries. Each segment is
    # integrated once. Only the reporting checkpoints split the total sum.
    cells = (values*weights[:, None]).reshape(-1, order, values.shape[1]).sum(axis=1)
    pieces = np.add.reduceat(cells, ids, axis=0)
    return np.cumsum(pieces[::-1], axis=0)


def propagate(a, stride, order, start, locked):
    ticks = np.arange(0, STEPS+1, stride)
    boundaries = np.sort(np.r_[ticks[(ticks > TE[-1]) & (ticks < TO)], TE, TO])
    ids = np.searchsorted(boundaries, TE[::-1])
    left = boundaries[:-1, None]
    length = np.diff(boundaries)[:, None]
    nodes, weights = np.polynomial.legendre.leggauss(order)
    ticks = (left+.5*length*(nodes+1)).reshape(-1)
    weights = (.5*DT*length*weights).reshape(-1)
    g, dg = hermite(a, stride, ticks)
    ge = hermite(a, stride, TE)[0]
    go = hermite(a, stride, TO)[0]
    c = 1/g
    dcback = integral(dg*c*c, weights, order, ids)
    position, fixed = [], []
    p = start*np.sqrt(go)
    for momenta, out in ((p, position), (locked, fixed)):
        for pi in momenta:
            speed = c*pi/np.sqrt(np.einsum('ij,j->i', c, pi*pi))[:, None]
            out.append(-integral(speed, weights, order, ids))
    local = p[None, :, :]/np.sqrt(ge[:, None, :])
    energy2 = 1+dcback @ (p*p).T
    assert np.min(energy2) > 0.
    norm2 = (local*local).sum(axis=2)
    null = float(abs(norm2-energy2).max())
    direction = local/np.sqrt(norm2)[:, :, None]
    return (np.stack(position, axis=1), direction, np.sqrt(energy2)), np.stack(fixed, axis=1), null


def distance(a, b, ruler):
    return (H*np.linalg.norm((a-b)*ruler[:, None, :], axis=2)).max(axis=1)


def errors(ref, obs, ruler):
    # atan2 is accurate for angles close to zero.
    angle = np.arctan2(np.linalg.norm(np.cross(ref[1], obs[1]), axis=2),
                       (ref[1]*obs[1]).sum(axis=2))
    return dict(distance_m=distance(ref[0], obs[0], ruler).tolist(),
                angle_rad=angle.max(axis=1).tolist(),
                freq_relative=abs(obs[2]/ref[2]-1).max(axis=1).tolist())


def run():
    a = data()
    start, locked, ruler, exact = truth()
    output = dict(metric='homogeneous diagonal Bianchi I, analytic null paths, not a portal solution',
                  steps=STEPS, window=WINDOW, windows=STEPS//WINDOW, dt=DT, h_m=H,
                  omega=OMEGA.tolist(), elapsed_cycles=(OMEGA*(TO-TE[-1])*DT/(2*np.pi)).tolist(),
                  dt_counts=LAGS.tolist(), observer_tick=TO, emitter_ticks=TE.tolist(),
                  travel_ns=((TO-TE)*DT*H/299792458*1.e9).tolist(),
                  rays=len(start), observed_directions=start.tolist(),
                  true_z=(exact[2][:, 0]-1).tolist(),
                  true_direction_change_rad=errors((exact[0], np.broadcast_to(start, exact[1].shape),
                                                   exact[2]), exact, ruler)['angle_rad'],
                  statistic='max over six directions at each lag. Distance uses exact emitter tetrad.',
                  quadrature='Gauss-Legendre 8 per Hermite cell; refinement compares order 5 vs 8',
                  spatial='1 point, Bianchi I translation symmetry',
                  locked='accumulated integral at exact common p_i, no observer-frame launch error')
    for name in ('dense', 'tier6', 'tier7', 'tier8', 'stride8', 'stride16', 'stride32'):
        entry = {}
        step = int(name[6:]) if name.startswith('stride') else 1
        if name.startswith('tier'):
            frames, entry = roundtrip(a, int(name[-1]))
            entry['vs_sampler_g_dg_max'] = check_reader(frames)
        else:
            frames = a[::step]
        row, fixed, null = propagate(frames, step, 8, start, locked)
        coarse = propagate(frames, step, 5, start, locked)[0]
        if name == 'dense':
            dense, common = row, fixed
        entry.update(vs_exact=errors(exact, row, ruler),
                     vs_dense=errors(dense, row, ruler),
                     locked_p_vs_dense_m=distance(common, fixed, ruler).tolist(),
                     locked_p_vs_exact_m=distance(exact[0], fixed, ruler).tolist(),
                     null_max_at_checkpoints=null,
                     refinement=errors(row, coarse, ruler))
        output[name] = entry
        print(name, 'longest lag vs exact (m, rad, df/f)', *(v[-1] for v in entry['vs_exact'].values()),
              'vs dense (m)', entry['vs_dense']['distance_m'][-1],
              'matched momenta (m)', entry['locked_p_vs_dense_m'][-1],
              'null', null, flush=True)
        assert null < 1.e-10 and max(entry['refinement']['distance_m']) < 1.e-10
    # Absolute checks for this benchmark. The ranking of two interpolants
    # for a particular endpoint phase is not a general accuracy criterion.
    for values in output['dense']['vs_exact'].values():
        assert max(values) < 1.e-9
    for tier in (6, 7, 8):
        for values in output['tier'+str(tier)]['vs_dense'].values():
            assert max(values) < 10.**-tier
    ROOT.mkdir(exist_ok=True)
    (ROOT/'long.json').write_text(json.dumps(output, indent=2, allow_nan=False)+'\n', encoding='utf8')


if __name__ == '__main__':
    run()
