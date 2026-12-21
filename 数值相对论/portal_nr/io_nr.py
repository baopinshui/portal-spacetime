"""Uniform-chart, completed-RK-step archival for coupled portal evolutions.

A run owns one *new* directory.  The first frame has absolute index first_step,
and the last has index first_step + total_steps.  info['origin'][0] is the
epoch of absolute step 0.  Use a new directory to resume a run.  Input arrays
are consumed synchronously and may be reused upon return from push().
"""
from bisect import bisect_right
from collections import OrderedDict
from contextlib import contextmanager
from itertools import product
import json
import math
import os
from pathlib import Path
import shutil
import sys
import zlib

import numpy as np

# Keep one implementation of the stream codec and Hermite basis.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
_old_path=os.environ.get("PATH","")
try:
    # This workstation already has the same Zstd runtime used for the samples.
    # Make it discoverable for the duration of the codec import only.
    _dll=Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin"
    if os.name=="nt" and (_dll/"zstd.dll").is_file():
        os.environ["PATH"]=_old_path+os.pathsep+str(_dll)
    from portal_archive_stream import StreamShard, StreamWriter
    from portal_archive_rays import weights
finally:
    os.environ["PATH"]=_old_path
    sys.path.pop(0)


_FORMAT = 'portal-nr-run-v1'
_PAIRS = [[i,j] for i in range(4) for j in range(i,4)]
_META = '__portal_checkpoint__'
_TILE = (12,12,16)


class ArchiveFull(OSError):
    """The byte budget or free-space guard blocked a write."""


def _plain(x):
    if isinstance(x, Path):
        return str(x)
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    raise TypeError(type(x).__name__)


def _json(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, default=_plain,
                      separators=(',', ':')).encode('utf8') + b'\n'


def _sync(f):
    f.flush()
    os.fsync(f.fileno())


def time_at(info,step):
    """Anchor to the actual RK clock, including the last bit at segment cuts."""
    clock=info.get('clock')
    if info.get('smart_time'):
        i=step-clock['step']
        times=info['times']
        if not 0<=i<len(times):raise ValueError('step outside stored physical clock')
        return times[i]
    if clock:return clock['tau']+(step-clock['step'])*info['spacing'][0]
    return info['origin'][0]+step*info['spacing'][0]


class _Limited:
    """Cap an individual seekable stream, including its final index rewrites."""
    def __init__(self, f, limit):
        self.base = f
        self.limit = limit

    def write(self, data):
        if self.base.tell() + memoryview(data).nbytes > self.limit:
            raise ArchiveFull("run budget or free space exhausted")
        return self.base.write(data)

    def __getattr__(self, name):
        return getattr(self.base, name)


@contextmanager
def _atomic(path, limit):
    part = path.with_suffix(path.suffix + '.part')
    with part.open('xb') as f:
        yield _Limited(f, limit)
        _sync(f)
    part.rename(path)


def load_checkpoint(path):
    """Return absolute step, experiment info, and named arrays. Never use .part."""
    path = Path(path)
    if path.is_dir():
        files = sorted(path.glob('checkpoint_*.npz'))
        if not files:
            raise FileNotFoundError(f'no complete checkpoint in {path}')
        path = files[-1]
    if path.suffix != '.npz':
        raise ValueError('expected checkpoint .npz')
    # Access every array to validate each ZIP CRC. Invalid latest checkpoints
    # raise rather than silently rewinding to an unrelated physical time.
    with np.load(path, allow_pickle=False) as src:
        meta = json.loads(src[_META].tobytes())
        if meta['format'] != _FORMAT:
            raise ValueError('checkpoint format')
        state = {k: src[k] for k in src.files if k != _META}
        if not state:
            raise ValueError('empty checkpoint')
    return meta['step'], meta['info'], state


class RunArchive:
    """Write tiled Hermite shards (or lossless FP64 frames), restarts and log.

    budget is the total logical file size ceiling, in bytes. reserve is the
    disk space left to the filesystem and unrelated jobs. Checkpoints are
    uncompressed FP arrays for predictable worst-case size and exact restarts.
    """
    def __init__(self, output, info, first_step, total_steps, window=16,
                 checkpoint_every=32, budget=2_200_000_000_000, workers=4,
                 tol=1.e-7, raw=False, reserve=256*2**20, fingerprint=False):
        self.root = Path(output)
        self.info = json.loads(_json(info))
        self.info.setdefault('pairs', _PAIRS)
        self.info.setdefault('periodic', ['z'])
        if self.info['pairs'] != _PAIRS or self.info['periodic'] != ['z']:
            raise ValueError('expected packed upper triangle and periodic z')
        ds = self.info['spacing']
        if len(ds) != 4 or min(ds) <= 0 or len(self.info['origin']) != 4:
            raise ValueError('expected positive spacing and origin [tau,x,y,z]')
        self.first = int(first_step)
        self.last = self.first + int(total_steps)
        self.window = int(window)
        self.every = int(checkpoint_every)
        self.workers = int(workers)
        self.budget = int(budget)
        self.reserve = int(reserve)
        self.tol = float(tol)
        if (self.first < 0 or self.last < self.first or self.last >= 10**12 or
                self.window < 1 or self.window & (self.window-1) or self.every < 0 or
                self.workers < 1 or self.reserve < 0 or self.budget <= 0 or
                not (0 < self.tol < float('inf'))):
            raise ValueError('invalid time range, power-of-two window, tolerances or resource limits')
        self.raw = bool(raw or self.first == self.last)
        self.fingerprint = bool(fingerprint)
        self.expected = self.first
        self.bytes = 0
        self.shape = None
        self.log = self.stream = None
        self._restart_size = 0
        self._closed = False
        self.root.mkdir(parents=True, exist_ok=True)
        if any(self.root.iterdir()):
            raise FileExistsError(f'archive output must be empty: {self.root}')

    def _limit(self):
        # self.bytes counts committed files plus the log. An open window is
        # excluded from that and already consumes disk space.
        active = self.stream.f.tell() if self.stream else 0
        free = shutil.disk_usage(self.root).free - self.reserve
        return min(self.budget - self.bytes - active, free)

    def _time(self, step):
        return time_at(self.info,step)

    def _begin(self, frame):
        self.shape = frame.shape
        meta = dict(format=_FORMAT, info=self.info, shape=self.shape, first_step=self.first,
                    last_step=self.last, window=self.window, checkpoint_every=self.every,
                    budget=self.budget, reserve=self.reserve, raw=self.raw, workers=self.workers,
                    tol=None if self.raw else [self.tol, self.tol*100],
                    fingerprint=self.fingerprint)
        path = self.root / 'run.json'
        with _atomic(path, self._limit()) as f:
            f.write(_json(meta))
        self.bytes += path.stat().st_size
        self.log = (self.root / 'steps.jsonl').open('xb')

    def _checkpoint_arrays(self, step, callback):
        state = callback()
        if not state or any(not isinstance(k,str) or not k.isidentifier() or k in (_META,'file','allow_pickle')
                            for k in state):
            raise ValueError('checkpoint callback must return named arrays')
        state = {k: np.asarray(a) for k,a in state.items()}
        if any(a.dtype.hasobject for a in state.values()):
            raise TypeError('checkpoint cannot contain Python objects')
        state[_META] = np.frombuffer(_json(dict(format=_FORMAT, info=self.info, step=step)), np.uint8)
        return state

    def _checkpoint(self, step, callback):
        state = self._checkpoint_arrays(step, callback)
        path = self.root / f'checkpoint_{step:012d}.npz'
        if sum(a.nbytes for a in state.values()) > self._limit():
            raise ArchiveFull('insufficient room for a restart')
        with _atomic(path, self._limit()) as f:
            np.savez(f, **state)
        self._restart_size = path.stat().st_size
        self.bytes += self._restart_size
        return path.name

    def _window_sink(self):
        return None

    def _start_window(self, step):
        remaining = self.last - step
        if self.every:
            remaining = min(remaining, self.every - (step-self.first) % self.every)
        # Greedy dyadic partition of short tails. All windows use the same
        # nominal span so adjacent endpoint values/slopes quantize identically.
        n = min(self.window, getattr(self,'window_cap',self.window), 1 << (remaining.bit_length()-1))
        self.stop = step + n
        name = f'metric_{step:012d}_{n}.g4c'
        info = dict(self.info, origin=[self._time(step), *self.info['origin'][1:]])
        # Guard the stream's initial header + index reservation before opening.
        # Its payload and all later index rewrites are limited at the file level.
        blocks = math.prod((s+b-1)//b for s,b in zip(self.shape[1:], _TILE))
        limit = self._limit() - self._restart_size
        if limit < len(_json(info)) + 2048 + 20 * blocks * (1 + (n+1)//2):
            raise ArchiveFull('insufficient room for another metric window and restart')
        w = StreamWriter(self.root/name, (n+1,*self.shape), info, self.tol, self.tol*100,
                         side=_TILE, workers=self.workers, spatial=True, nominal=self.window,
                         wide='clock' in self.info or self.info.get('until_limit',False),
                         sink=self._window_sink())
        w.f = _Limited(w.f, limit)
        self.stream = w

    def _feed(self, frame):
        w = self.stream
        w.f.limit = w.f.tell() + self._limit() - self._restart_size
        w.feed(frame)

    def _metric(self, step, frame, entry):
        if self.raw:
            path = self.root / f'metric_{step:012d}.npy'
            if frame.nbytes + 128 > self._limit() - self._restart_size:
                raise ArchiveFull('insufficient room for a raw frame and restart')
            if not np.isfinite(frame).all():
                raise ValueError('nonfinite metric')
            with _atomic(path, self._limit() - self._restart_size) as f:
                # Write through our byte guard, not via ndarray.tofile(fd).
                np.lib.format.write_array_header_1_0(f, np.lib.format.header_data_from_array_1_0(frame))
                f.write(memoryview(frame).cast('B'))
            size = path.stat().st_size
            entry.update(metric=path.name, metric_bytes=size)
            self.bytes += size
        elif self.stream is not None:
            self._feed(frame)
            if step == self.stop:
                w = self.stream
                stats = w.finish()
                self.stream = None
                entry.update(metric=w.path.name, metric_bytes=stats['bytes'],
                             carry_bytes=stats['carry_bytes'], midpoints=stats['midpoints'])
                self.bytes += stats['bytes']

    def push(self, step, frame, checkpoint_callback, diagnostics, *, finish=False):
        """Synchronous. Pass every completed state, including the initial state."""
        if self._closed or step != self.expected or step > self.last:
            raise ValueError(f'expected next completed step {self.expected}')
        if (frame.dtype != np.float64 or frame.ndim != 4 or frame.shape[0] != 20 or
                not frame.flags.c_contiguous or min(frame.shape) <= 0):
            raise ValueError('C-order FP64 [20,nx,ny,nz] required')
        if step == self.first:
            self._begin(frame)
        if frame.shape != self.shape:
            raise ValueError('grid shape changed within a run')
        entry = dict(step=int(step), tau=self._time(step), diagnostics=diagnostics)
        if finish and (self.raw or (self.stream is not None and step==self.stop)):
            self.last=step
            entry['early_finish']=True
        if self.fingerprint:
            entry['fp64_crc32'] = zlib.crc32(frame)
        need_checkpoint = (step in (self.first,self.last) or
                           (self.every and (step-self.first) % self.every == 0))
        if step == self.first:
            entry['checkpoint'] = self._checkpoint(step, checkpoint_callback)
        try:
            self._metric(step, frame, entry)
        except (ArchiveFull, OverflowError):
            # Preserve a finite, synchronized state even if a source becomes
            # incompressible or outgrows its integer representation.
            if step != self.first and self._restart_size and self._limit() >= self._restart_size:
                self._checkpoint(step, checkpoint_callback)
            raise
        if need_checkpoint and step != self.first:
            entry['checkpoint'] = self._checkpoint(step, checkpoint_callback)
        entry['committed_before_log'] = self.bytes
        line = _json(entry)
        if len(line) > self._limit():
            raise ArchiveFull('no room for step diagnostics')
        self.log.write(line)
        self.bytes += len(line)
        if need_checkpoint or ('metric' in entry and not self.raw):
            _sync(self.log)
        if not self.raw and step < self.last and self.stream is None:
            try:
                self._start_window(step)
                self._feed(frame)
            except (ArchiveFull, OverflowError):
                if not need_checkpoint and self._limit()>=self._restart_size:
                    self._checkpoint(step, checkpoint_callback)
                raise
        self.expected += 1
        return entry

    def close(self, verify=True):
        if self._closed:
            return
        self._closed = True
        if self.stream:
            self.stream.__exit__(None,None,None)
            self.stream = None
        if self.log:
            self.log.close()
        if verify and self.expected != self.last + 1:
            raise RuntimeError('archive closed before final step')

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close(verify=exc_type is None)


def _segments(q, count, width):
    """One stencil may cross tile boundaries, including the last azimuthal seam."""
    i = 0
    while i < 4:
        p = (q+i-1) % count
        base = p//width * width
        take = min(4-i, count-p, base+width-p)
        yield base, slice(i,i+take), slice(p-base,p-base+take)
        i += take


def _interpolate(a, ds, u, r):
    """Same tensor-product polynomial for g and all four partials, no background."""
    dt = ds[0]
    (x,dx),(y,dy),(z,dz) = [weights(float(v),float(h)) for v,h in zip(r,ds[1:])]
    basis = [x,y,z]
    rows = []
    for i, b in enumerate([None,dx,dy,dz]):
        v = list(basis)
        if i:
            v[i-1] = b
        rows.append(np.einsum('i,j,k->ijk',*v).ravel())
    # Do the linear spatial contractions first, then cubic Hermite in time.
    values = (a.reshape(2,20,-1) @ np.stack(rows).T).reshape(2,2,10,4)
    (q0,v0),(q1,v1) = values
    h = u*u*(3-2*u)
    q = (1-h)*q0 + h*q1 + dt*u*(1-u)*((1-u)*v0-u*v1)
    dq = (6*u*(1-u)/dt)*(q1-q0) + (1-4*u+3*u*u)*v0 + (3*u*u-2*u)*v1
    out = np.empty((5,4,4), dtype=np.float64)
    for k,(i,j) in enumerate(_PAIRS):
        out[0,i,j] = out[0,j,i] = q[k,0]
        out[1,i,j] = out[1,j,i] = dq[k,0]
        out[2:,i,j] = out[2:,j,i] = q[k,1:]
    return out


class ArchiveReader:
    """Bounded LRU of decoded spatial tiles for a single fixed grid. One per thread.

    In an interrupted run, only the contiguous prefix of published metric data
    is accessible. Use .last, not the planned endpoint in run.json.
    """
    def __init__(self, output, capacity=8, *, storage_raw=None, from_step=None):
        self.root = Path(output)
        meta = json.loads((self.root/'run.json').read_bytes())
        if meta['format'] != _FORMAT or capacity < 1:
            raise ValueError('archive format or cache capacity')
        self.info = meta['info']
        self.ds = np.asarray(self.info['spacing'],float)
        self.origin = np.asarray(self.info['origin'],float)
        self.shape = tuple(meta['shape'])
        self.first = meta['first_step'] if from_step is None else from_step
        self.raw = meta['raw'] if storage_raw is None else storage_raw
        self.capacity = capacity
        self._cache = OrderedDict()
        self._window = None
        self._base = None
        self._paths = {}
        cursor = self.first
        pattern = 'metric_*.npy' if self.raw else 'metric_*.g4c'
        for p in sorted(self.root.glob(pattern)):
            parts = p.stem.split('_')
            start = int(parts[1])
            if from_step is not None and start < from_step:
                continue
            if start != cursor:
                raise ValueError('missing or overlapping metric data')
            n = 1 if self.raw else int(parts[2])
            self._paths[start] = (p,n)
            cursor += n
        if not self._paths:
            raise FileNotFoundError('no published metric data')
        self.last = cursor-1 if self.raw else cursor
        if self.last > meta['last_step']:
            raise ValueError('unexpected metric steps')
        self._steps = list(self._paths)
        if self.info.get('smart_time'):
            # Spatial codec uses a uniform predictor, never used as physical time.
            # Published knots come from the fsynced, per-step physical clock.
            start=self.info['clock']['step']
            times=[]
            with (self.root/'steps.jsonl').open('rb') as log:
                for line in log:
                    if start+len(times)>self.last:break
                    r=json.loads(line)
                    if r['step']!=start+len(times):raise ValueError('missing physical time knot')
                    times.append(r['tau'])
            if (len(times)!=self.last-start+1 or times[0]!=self.info['clock']['tau']
                    or not np.isfinite(times).all() or np.any(np.diff(times)<=0)):
                raise ValueError('incomplete or invalid physical time knots')
            self.info['times']=times

    def close(self):
        self._cache.clear()
        if self._window:
            self._window.__exit__(None,None,None)
            self._window = None
        self._base = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def _select(self, step):
        if not self.first <= step <= self.last:
            raise ValueError('outside recorded times')
        if self.raw:
            return
        base = self._steps[bisect_right(self._steps,step)-1]
        if base == self._base:
            return
        self.close()
        p,n = self._paths[base]
        w = StreamShard(p)
        if (w.shape != (n+1,*self.shape) or w.meta['origin'] !=
                [time_at(self.info,base),*self.origin[1:]] or
                w.meta['spacing'] != self.info['spacing']):
            w.__exit__(None,None,None)
            raise ValueError('metric header and run metadata disagree')
        self._window = w
        self._base = base

    def _get(self, key):
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        if len(self._cache) >= self.capacity:
            self._cache.popitem(last=False)
        if self.raw:
            block = np.load(self._paths[key][0], mmap_mode='r', allow_pickle=False)
            if block.shape != self.shape or block.dtype != np.float64:
                raise ValueError('raw metric shape or dtype')
        else:
            block = self._window.read(key)
        self._cache[key] = block
        return block

    def frame(self, step):
        """Materialize one FP64 [20,nx,ny,nz] frame. Prefer at() for local queries."""
        if int(step) != step:
            raise ValueError('integer time index required')
        step = int(step)
        self._select(step)
        if self.raw:
            return self._get(step).copy()
        out = np.empty(self.shape)
        for key in self._window.index:
            idx = tuple(slice(j,j+d) for j,d in zip(key,self._window.side))
            out[(slice(None),*idx)] = self._get(key)[step-self._base]
        return out

    def at(self, tau, xyz):
        """Return delta g and tau,x,y,z partials as a [5,4,4] array."""
        if self.info.get('smart_time'):
            raise ValueError('use adaptive_io.ArchiveReader on the parent run for physical time')
        t = (tau-self.origin[0])/self.ds[0]
        closest = round(t)
        if abs(t-closest) <= 8*np.finfo(float).eps*max(1,abs(t)):
            t = closest
        if not self.first <= t <= self.last:
            raise ValueError('outside recorded times')
        step = self.last-1 if t == self.last and self.first < self.last else math.floor(t)
        self._select(step)
        grid = (np.asarray(xyz,float)-self.origin[1:])/self.ds[1:]
        if grid.shape != (3,):
            raise ValueError('expected x,y,z')
        nearest = np.rint(grid)
        close = np.abs(grid-nearest) <= 8*np.finfo(float).eps*np.maximum(1.,np.abs(grid))
        grid[close] = nearest[close]
        q = [math.floor(f) for f in grid]
        for i,n in enumerate(self.shape[1:3]):
            if grid[i] == n-2:
                q[i] -= 1
            if q[i] < 1 or q[i]+2 >= n:
                raise ValueError('requested point needs an exterior chart halo')
        a = np.empty((2,20,4,4,4))
        if self.raw:
            k = np.arange(q[2]-1,q[2]+3) % self.shape[3]
            for i in (0,1):
                v = self._get(min(step+i,self.last))
                a[i] = v[:,q[0]-1:q[0]+3,q[1]-1:q[1]+3][:,:,:,k]
        else:
            ranges = [_segments(j,n,d) for j,n,d in zip(q,self.shape[1:],self._window.side)]
            i = step - self._base
            for combo in product(*ranges):
                key,dst,src = zip(*combo)
                a[(slice(None),slice(None),*dst)] = self._get(key)[(slice(i,i+2),slice(None),*src)]
        return _interpolate(a,self.ds,t-step,grid-q)
