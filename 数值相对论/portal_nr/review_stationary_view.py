"""Build a standalone review of stored v17 data. Never starts the evolution."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

if __package__:
    from . import impact_bridge as bridge, impact_bridge_slicing as sl
    from .impact_stationary_surface_map import Surface
else:
    import impact_bridge as bridge, impact_bridge_slicing as sl
    from impact_stationary_surface_map import Surface

HERE = Path(__file__).resolve().parent
def committed(root, after):
    stamps = []
    for path in sorted(root.glob('state_[0-9]*')):
        if not (path/'manifest.json').is_file() or not (path/'fields.npz').is_file():
            continue
        step = int(path.name[6:])
        if step > after:
            stamps.append(step)
    if not stamps:
        raise ValueError(f'no committed state after step {after} in {root}')
    return stamps


def series(folder, branch28, standalone=False, branch31=False):
    if standalone:
        yield None, committed(folder, 0)
        return
    yield 17, range(24, 145, 24)
    if not (branch28 or branch31):
        yield 27, (*range(156, 241, 12), 247)
        return
    yield 27, range(156, 193, 12)
    # Take a snapshot of committed checkpoints before reading a growing log.
    if branch31:
        yield 28, range(204, 241, 12)
        yield 31, committed(folder/'pilot31', 240)
        return
    stamps = committed(folder/'pilot28', 192)
    yield 28, tuple(i for i in stamps if i % 12 == 0 or i == stamps[-1])


def prepare(folder, branch28=False, diagnostic_step=None, *, standalone=False, branch31=False):
    # Same clock as impact_stationary_solid.clock, without the solver imports.
    atlas = sl.at.Atlas(core=.009, shoulder=.129)
    clock = sl.Slicing(atlas, .43, 1.67, .32, True)
    rim = bridge.Rim(slicing=clock)
    nz, cells, n = 24, 8, 9
    if standalone:
        plan = json.loads((folder/'plan.json').read_text('utf8'))
        if not plan.get('whole') or plan['current']['steps'] != 0:
            raise ValueError('--run requires a whole-rim archive starting at first contact')
        nz, cells = (plan['config'][k] for k in ('azimuth', 'resolution'))
        n = plan['coverage']['material_shape'][0]
    dx = 2*rim.pair.a / cells
    grid = SimpleNamespace(rim=rim, dx=dx, nz=nz,
                           basis=np.diag([1., 1., 1., 2*np.pi*rim.pair.R/(nz*dx)]))
    surface = Surface(SimpleNamespace(grid=grid, s0=0.))
    r = np.arange(n-1)
    ix = np.r_[r, r*0+n-1, n-1-r, r*0]
    iy = np.r_[r*0, r, r*0+n-1, n-1-r]
    a = np.linspace(-rim.pair.a, rim.pair.a, n)
    x = np.stack(np.meshgrid(a, a, dx*np.arange(nz), indexing='ij'), axis=-1)
    frames, rows = [], [[0., 0., 0., 0., 0., None]]
    total = np.zeros(2)

    def frame(run, step, X, heat):
        if X.shape != (2, n, n, nz, 3) or heat.shape != X.shape[:-1]:
            raise ValueError('unexpected material layout')
        points = X[:, ix, iy].reshape(-1, 3)
        coords, _, mask = surface.images(points)['outer']
        # A zero code is an atlas cut. Keep the side of the *current* point.
        coords[~mask] = 0.
        bank = np.sign(points[:, 0]).astype(int) * mask
        frames.append(dict(run=run, step=step, t=rows[step][0],
                           xyz=np.round(coords.ravel(), 7).tolist(), side=bank.tolist(),
                           heat=np.round(heat.ravel(), 9).tolist()))

    frame(0, 0, np.stack([x, x]), np.zeros((2, n, n, nz)))
    for run, stamps in series(folder, branch28, standalone, branch31):
        root = folder if standalone else folder / f'pilot{run}'
        plan = json.loads((root / 'plan.json').read_text('utf8'))
        current = plan['current']
        cfg = plan['config']
        if (current['anchor'] != 0. or cfg['resolution'] != cells or cfg['azimuth'] != nz or
                cfg['grading'] != 0. or any(getattr(rim.pair, k) != val
                for k, val in plan['coverage']['physical'].items())):
            raise ValueError('incompatible reference geometry')
        if current['steps'] != len(rows)-1 or abs(current['s']-rows[-1][0]) > 1.e-12:
            raise ValueError('discontinuous restart')
        with (root / 'steps.jsonl').open(encoding='utf8') as log:
            for line in log:
                record = json.loads(line)
                step = record['steps']
                if step != len(rows) or record['s'] <= rows[-1][0]:
                    raise ValueError('discontinuous diagnostics')
                m = record['material'][0]
                total += m['impulse']
                rows.append([record['s'], *total, *m['heat'], record['max_constraint']])
                if step in stamps:
                    directory = root / f'state_{step:09d}'
                    meta = json.loads((directory/'manifest.json').read_text('utf8'))
                    if meta['steps'] != step or abs(meta['s']-record['s']) > 1.e-12:
                        raise ValueError('mismatched archive time')
                    with np.load(directory/'fields.npz') as z:
                        frame(run, step, z['ring_X'], z['ring_e'])
                if step == stamps[-1]:
                    break
        if frames[-1]['step'] != stamps[-1]:
            raise ValueError('missing requested output')
    first = diagnostic_step
    if first is None:
        first = next((i for i, row in enumerate(rows) if i and row[5] > 500.), len(rows))
    default = max(f['step'] for f in frames if f['step'] < first)
    return dict(frames=frames, rows=rows, perimeter=(ix*n+iy).tolist(), n=n, nz=nz,
                first=first, defaultStep=default, branch28=branch28, branch31=branch31, standalone=standalone, manual=diagnostic_step is not None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('E:/portal_nr/validation_v17'))
    src = parser.add_mutually_exclusive_group()
    src.add_argument('--run', type=Path, help='single whole-rim run from first contact with uniform material labels')
    src.add_argument('--branch31', action='store_true', help='follow the exterior fourth-order probe after step 240')
    src.add_argument('--branch28', action='store_true', help='follow pilot28 after pilot27 step 192')
    parser.add_argument('--diagnostic-step', type=int, help='mark this and later steps as diagnostic only')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.diagnostic_step is not None and args.diagnostic_step <= 0:
        parser.error('--diagnostic-step must be positive')
    if args.run is not None and args.out is None:
        args.out = args.run/'双门回放.html'
    if args.branch31 and args.out is None:
        args.out = HERE/'logs/common/v17/双门回放_外域改进.html'
    if args.out is None:
        name = '双门回放_改进.html' if args.branch28 else '双门回放.html'
        args.out = HERE/'logs/common/v17'/name
    data = prepare(args.run or args.data, args.branch28, args.diagnostic_step, standalone=args.run is not None,
                   branch31=args.branch31)
    template = Path(__file__).with_suffix('.html.in').read_text('utf8')
    page = template.replace('/*ARCHIVE*/', json.dumps(data, separators=(',', ':'), allow_nan=False))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding='utf8')
    print(args.out, len(data['frames']), 'frames,', len(page), 'characters')
    for f in data['frames']:
        print(f['step'], round(f['t'], 6), np.count_nonzero(f['side']), max(f['heat']))


if __name__ == '__main__':
    main()
