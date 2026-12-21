"""Build a self-contained viewer of the planar run without opening a CUDA context."""
import argparse
import base64
import datetime
import gzip
import io
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import h5py
import numpy as np

from equator import FrozenRange, jsonstr, progress

HERE = Path(__file__).resolve().parent
TARGET = HERE / '二维钢材预览.html'


def write_chunk(out, key, raw):
    out.write(f'<script id="{key}" type="application/octet-stream">'.encode())
    out.write(base64.b64encode(gzip.compress(raw, compresslevel=2, mtime=0)))
    out.write(b'</script>\n')


def encode_frame(out, frames, frame, q, d, g, rear, triangles):
    # Stored coordinates are x,s,b. All fields except b are element values.
    s = q[:, 1]
    tail = int(rear[np.argmin(s[rear])])
    if abs(s[tail] - g[8]) > 1.e-10:
        raise ValueError('The original rear does not match the recorded minimum.')
    d = np.asarray(d, dtype='<f4')
    active = d[:, 2] < 1
    attached = np.zeros(len(s), dtype=bool)
    attached[triangles[active]] = True
    info = dict(i=frame, t=float(g[5]), ta=float(g[1]), ls=float(g[0]),
                entry=float(g[3]), exit=float(g[11]), rear=float(s[tail]), tail=tail,
                peak=float(d[:, 1].max()), plastic=float(d[active, 4].max(initial=0)),
                broken=int((~active).sum()), free=int((~attached).sum()),
                jmin=float(d[active, 0].min(initial=1)), jmax=float(d[active, 0].max(initial=1)))
    if frames and info['t'] <= frames[-1]['t']:
        raise ValueError('Non-monotone B clock')
    # Group bytes with the same significance before gzip. Keep every triangle.
    values = np.concatenate((s, q[:, 0], q[:, 2], d[:, 1], d[:, 2], d[:, 0], d[:, 4])).astype('<f4')
    write_chunk(out, 'f' + str(len(frames)), values.view('u1').reshape(-1, 4).T.tobytes())
    frames.append(info)


def snapshot(root, out):
    status = progress(root)
    frames = []
    with FrozenRange(root / 'simulation.h5') as raw, h5py.File(raw, 'r') as h:
        c = json.loads(h.attrs['config_json'])
        if c['schema'] != 'weyl-xs-steel-1':
            raise ValueError('Expected a planar steel job')
        triangles = h['triangles'][:].astype('<u4')
        rear = h['original_rear'][:]
        ref = h['reference'][:]
        # The checkerboard is attached to the undeformed material.
        grid = np.floor((ref[triangles].mean(axis=1) / c['side'] + .5) * 16).astype('u1')
        paint = grid[:, 0] * 16 + grid[:, 1]
        write_chunk(out, 'topology', triangles.T.tobytes() + paint.tobytes())
        tr = h['trajectory']
        end = min(status['frame'], int(h.attrs['frame']), *(len(v) - 1 for v in tr.values()))
        if end < 0:
            raise ValueError('No published trajectory frames')
        for i in range(end + 1):
            encode_frame(out, frames, i, tr['q'][i], tr['fields'][i], tr['g'][i], rear, triangles)
            if i % 10 == 0:
                print(f'正在导出二维网格   {i + 1} / {end + 1}', flush=True)

    # checkpoint.h5 is atomically replaced by the worker. Only take a newer
    # state of this exact frame prefix, never checkpoint.new.h5 or an older run.
    checkpoint = root / 'checkpoint.h5'
    if checkpoint.exists() and status['phase'] != 'complete':
        with h5py.File(io.BytesIO(checkpoint.read_bytes()), 'r') as h:
            g = h['g'][:]
            if h.attrs['frame'] == end and g[5] > frames[-1]['t'] + 1.e-9:
                encode_frame(out, frames, None, h['q'][:][:, [0, 2, 3]], h['diag'][:], g, rear, triangles)
    return dict(frames=frames, phase=status['phase'], source=root.name,
                stamp=datetime.datetime.now().strftime('%m-%d %H:%M:%S'),
                n=c['n'], nv=len(ref), nt=len(triangles), dx=c['dx'], side=c['side'],
                front=c['front_time_A'], half=c['half_depth'], radius=c['radius_B'],
                target=c['target_s'], fps=c['fps'])


def export(root):
    template = (HERE / 'planar.template.html').read_text(encoding='utf-8')
    before, after = template.split('__FRAMES__')
    with NamedTemporaryFile(dir=HERE, prefix='planar-', suffix='.tmp', delete=False) as out:
        path = Path(out.name)
        try:
            out.write(before.encode())
            data = snapshot(root, out)
            summary = jsonstr(data).replace('<', r'\u003c')
            out.write(after.replace('__SUMMARY__', summary).encode())
            out.close()
            os.replace(path, TARGET)
        finally:
            out.close()
            path.unlink(missing_ok=True)
    last = data['frames'][-1]
    print(f"{TARGET}   {TARGET.stat().st_size / 2**20:.1f} MiB")
    print(f"已导出 {len(data['frames'])} 个时刻，B 门钟至 {last['t']:.6f} s。")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--open', action='store_true')
    args = parser.parse_args()
    root = Path((HERE / 'planar-latest.txt').read_text(encoding='utf-8-sig').strip())
    export(root)
    if args.open:
        os.startfile(TARGET)
