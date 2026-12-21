"""Check the single-portal v10 restart without evolving. Add --start to run.

    launch_v10.py --start
    launch_v10.py --stop full_17
    launch_v10.py --continue-from full_17 --start

Every continuation owns a new archive. The original step 630 and all
intermediate branches remain available to the spacetime reader.
"""
import argparse
import ast
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zlib

import numpy as np

if __package__:
    from .launch_v9 import settings as v9_settings
else:
    from launch_v9 import settings as v9_settings


here = Path(__file__).resolve().parent
logs = here / 'logs'
data = Path('E:/portal_nr')
settings = [*v9_settings, '--adaptive-v10']
i = settings.index('--quality-limit')
settings[i:i+2] = ['--no-quality-limit']
settings[settings.index('--reserve-gb')+1] = '0'


def run_name(value):
    if not re.fullmatch(r'full_[0-9]+', value):
        raise argparse.ArgumentTypeError('expected a run name such as full_17')
    return value


def previous(run):
    record = json.loads((logs / run / 'launch.json').read_bytes())
    if record['version'] != 'v10' or Path(record['archive']) != data / run:
        raise ValueError(f'{run} is not a v10 branch in {data}')
    return record


def branch_point(parent):
    if parent == 'full_06':
        return 630
    previous(parent)
    with (logs / parent / 'run.log').open(encoding='utf8') as stream:
        last = None
        for line in stream:
            if line.strip():
                last = line
    if not last or not last.startswith('{') or '"stop"' not in last:
        raise ValueError(f'{parent} has no sealed final record. Wait for the synchronized stop.')
    # A failure can leave a display-only midpoint as the last published
    # record. Use the solver's own synchronized restart selection.
    if __package__:
        from .production import restart_path
    else:
        from production import restart_path
    checkpoint = restart_path(data / parent, v9=True)
    step = int(checkpoint.stem.split('_')[-1])
    if step > int(json.loads(last)['last']):
        raise ValueError('checkpoint is newer than the sealed record')
    return step


def plan(parent, run):
    if __package__:
        from .adaptive_v10 import settings as controller_settings
    else:
        from adaptive_v10 import settings as controller_settings
    out, log = data / run, logs / run
    if out.exists() or log.exists():
        raise FileExistsError(f'{run} already exists. Use a fresh --run name.')
    # Production checks the actual frame, staging and checkpoint space on each mesh.
    step = branch_point(parent)
    checkpoint = data / parent / f'checkpoint_{step:012d}.npz'
    with np.load(checkpoint, allow_pickle=False) as z:
        meta = json.loads(z['__portal_checkpoint__'].tobytes())
        f = meta['info']
        tau = f['times'][-1]
        t = tau * f['h_m']
        if (meta['step'] != step or f['restart_phase'] != 'synchronized'
                or f['config']['a_m'] != .3 or f['config']['radius_m'] != 2.
                or f['config']['nz'] != 128 or not np.isfinite(t)):
            raise ValueError(f'unexpected or unsynchronized restart {checkpoint}')
        if parent == 'full_06' and (f.get('adm_transfer') or f['rim']['total'] != [0, 0]
                                    or abs(t - .673797431699841) > 1.e-12):
            raise ValueError('unexpected state at step 630')
        crc = {}
        for key in ('metric', 'material', 'exterior'):
            a = z[key]
            if a.dtype != np.float64 or not np.isfinite(a).all():
                raise ValueError(f'invalid {key} in {checkpoint}')
            crc[key] = zlib.crc32(a)
            del a
    args = ['-B', '-X', 'utf8', '-u', str(log / 'source' / 'production.py'),
            '--resume', str(checkpoint), '--output', str(out),
            '--stop-file', str(log / 'stop.request'), *settings]
    return dict(cwd=str(here.parent), python=sys.executable, version='v10',
                predecessor=parent, archive=str(out), previous_archive=str(data / parent),
                previous_stdout=str(logs / parent / 'run.log'), stdout=str(log / 'run.log'),
                stderr=str(log / 'error.log'), resume=str(checkpoint), arguments=args,
                initial_step=step, initial_tau=tau, initial_t=t,
                initial_metric_crc32=crc['metric'], parent_checksums=crc,
                radius_m=2., a_m=.3, h_m=f['h_m'], c=1, until_limit=True,
                target_t=None, target_tau=None, total_wall_s=None, deadline=None, pipeline=True,
                reserve_bytes=0, quality_limit=None, rim_planes=48, face_batch=16,
                label_charge=dict(reference_step=0, normalization='per-phase initial L1',
                                  derivative_orders=[4, 2], diagnostic_only=True),
                gravity_cfl=.40, project_every=0, lapse_driver=[2., 1.6], adaptive_v10=True,
                continuous=dict(version=2, gain=.3, damping=3., ko=.2, restore=.4,
                                shear=True, filter=0., component_join_step=630, adaptive_v10=controller_settings()))


def snapshot(root, env):
    # Follow local imports including the deferred regrid and archive paths.
    # CUDA sources and the sibling tests/ codec are read by filename.
    src, tests = root / 'source', root / 'tests'
    src.mkdir()
    tests.mkdir()
    pending = {'production', 'adaptive_v10', 'tangent'}
    while pending:
        module = pending.pop()
        path = src / f'{module}.py'
        if path.exists():
            continue
        shutil.copy2(here / path.name, path)
        for node in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
            if isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [alias.name for alias in node.names]
            else:
                continue
            pending.update(name for name in names if (here / f'{name}.py').is_file())
    for name in ('elastic.cu', 'patches.cu', 'subcycle.cu'):
        shutil.copy2(here / name, src / name)
    for path in (here.parent / 'tests').glob('portal_archive*.py'):
        shutil.copy2(path, tests / path.name)
    shutil.copy2(here / 'monitor.ps1', root / 'monitor.ps1')
    # Check the exact files that will be started, without creating an archive.
    help_text = subprocess.check_output(
        [sys.executable, '-B', '-X', 'utf8', str(src / 'production.py'), '--help'],
        cwd=here.parent, env=env)
    if b'--adaptive-v10' not in help_text:
        raise RuntimeError('production.py does not expose --adaptive-v10')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--start', action='store_true')
    action.add_argument('--stop', type=run_name, metavar='RUN',
                        help='request a synchronized checkpoint and stop')
    parser.add_argument('--continue-from', type=run_name, metavar='RUN',
                        help='resume a sealed v10 run in a fresh branch')
    parser.add_argument('--run', type=run_name, help='new branch name (default full_17 for step 630)')
    a = parser.parse_args()
    if a.stop:
        if a.run or a.continue_from:
            parser.error('--stop only takes the name of the active run')
        previous(a.stop)
        request = logs / a.stop / 'stop.request'
        request.touch()
        print(f'Synchronized stop requested via {request}')
        return
    parent = a.continue_from or 'full_06'
    run = a.run or ('full_17' if parent == 'full_06' else f'full_{int(parent[5:])+1:02d}')
    p = plan(parent, run)
    log = logs / run
    env = dict(os.environ, NUMBA_NUM_THREADS='6', OPENBLAS_NUM_THREADS='1')
    with tempfile.TemporaryDirectory(prefix='portal_v10_check_') as tmp:
        snapshot(Path(tmp), env)
        if not a.start:
            print(json.dumps(p, ensure_ascii=False, indent=2))
            return
        shutil.copytree(tmp, log)
    with open(p['stdout'], 'xb') as stdout, open(p['stderr'], 'xb') as stderr:
        now = datetime.now().astimezone().isoformat()
        child = subprocess.Popen([sys.executable, *p['arguments']], cwd=p['cwd'], env=env,
                                 stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    p.update(launch_time=now, origin_time=now, solver_start=now, launcher_pid=child.pid)
    for name in ('launch.json', 'resume.json'):
        (log / name).write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf8')
    print(f'PID {child.pid}, {p["stdout"]}', flush=True)


if __name__ == '__main__':
    main()
