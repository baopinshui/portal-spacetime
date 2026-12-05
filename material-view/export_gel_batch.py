"""Attach a v3.3 scene exporter to an existing three-direction gel batch."""
import argparse
import json
import os
import time
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from export import export
sys.path.append(str(Path(__file__).resolve().parents[1]/'offline-rim'))
from preview_three import export_direction


DIRECTIONS = [('exterior_radial', '门外径向'), ('interior_radial', '门内径向'), ('normal_face', '法向入射')]


def attach(batch):
    output = batch / 'v3.3光线追踪场景'
    output.mkdir(exist_ok=True)
    lock = output / 'export.lock'
    status = output / 'status.json'
    ready = []

    def publish(phase, **fields):
        record = dict(status=phase, pid=os.getpid(), completed=ready, **fields)
        tmp = status.with_suffix('.tmp')
        tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf8')
        tmp.replace(status)

    with lock.open('x') as handle:
        handle.write(str(os.getpid()))
    def export_case(mode,label):
        folder=batch/mode/'gel'
        preview=export_direction(folder,label)
        target = output / label
        staging = output / (label + '.partial')
        if not target.exists():
            export(batch / mode / 'gel' / 'simulation.h5', staging, stride=6)
            staging.rename(target)
        scene = json.loads((target / 'scene.json').read_text(encoding='utf8'))
        manifest = json.loads((target / scene['elasticResult']['asset']).read_text(encoding='utf8'))
        if not manifest['complete'] or not all((target / p['file']).stat().st_size == p['bytes'] for p in manifest['packets']):
            raise RuntimeError('Incomplete scene: ' + label)
        return dict(direction=mode, preview=str(preview), folder=str(target), end=manifest['end'], packets=len(manifest['packets']))

    try:
        jobs={}
        with ThreadPoolExecutor(max_workers=len(DIRECTIONS)) as pool:
            while len(ready)<len(DIRECTIONS):
                for mode,label in DIRECTIONS:
                    folder=batch/mode/'gel'
                    if mode not in jobs and (folder/'summary.json').is_file() and not (folder/'run.lock').exists():
                        jobs[mode]=pool.submit(export_case,mode,label)
                ready[:]=[job.result() for job in jobs.values() if job.done()]
                active=[mode for mode,job in jobs.items() if not job.done()]
                waiting=[mode for mode,_ in DIRECTIONS if mode not in jobs]
                publish('exporting' if active else 'waiting_for_direction', exporting=active, waiting=waiting)
                if len(ready)==len(DIRECTIONS):
                    break
                worker=json.loads((batch/'batch-status.json').read_text(encoding='utf8'))
                if waiting and worker['status']=='failed':
                    raise RuntimeError(worker.get('error','Solver stopped before all directions finished'))
                time.sleep(5)
        publish('finished')
    except Exception as exc:
        publish('failed', error=str(exc))
        raise
    finally:
        lock.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    attach(parser.parse_args().batch.resolve())
