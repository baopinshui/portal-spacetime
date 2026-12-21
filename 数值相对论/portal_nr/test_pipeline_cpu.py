"""Small CPU-only trials of the production archive handoff and recovery path."""
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
from threading import Event
import zlib

import numpy as np
import pytest

if __package__:
    from . import pipeline as pipe
else:
    import pipeline as pipe


SHAPE = (13, 7, 4)  # Two tiles, including a short edge.
DT = 1 / 128


@pytest.mark.parametrize('extra,expected', [
    (0,344), (15,344), (16,352), (32,360), (2048,688),
])
def test_spare_staging_budget(extra,expected):
    need=dict(frame=1318809600,external=112000000,host=11000<<20,stage_bytes=344<<20)
    host=(11000+extra)<<20
    pipe.fit_stage(need,1,host)
    assert need['stage_bytes']==expected<<20
    assert need['host']==(11000+2*(expected-344))<<20
    assert need['host']<=host
    pipe.fit_stage(need,8,100000<<20)
    assert need['stage_bytes']==2048<<20


def reference_pack(code,meta):
    """Byte oracle for the pre-optimization NumPy layout."""
    flat=code.ravel()
    if not flat.any():return b'',0
    mask=flat!=0
    words=flat[mask]
    width=4
    if meta.get('wide_codes'):
        high=words.max()
        width=1 if high<256 else 2 if high<65536 else 4 if high<4294967296 else 8
    words=words.astype('<u'+str(width),copy=False)
    raw=np.packbits(mask).tobytes()+words.view('u1').reshape(-1,width).T.tobytes()
    return pipe.adaptive.codec.archive.compress(raw,meta['codec'],meta['level']),len(raw)


@pytest.mark.parametrize('wide,peak', [
    (False,0),(False,255),(False,2**32-1),
    (True,0),(True,1),(True,255),(True,256),(True,65535),(True,65536),
    (True,2**32-1),(True,2**32),(True,2**60-1),
])
def test_sparse_bytes_compatibility(wide,peak):
    codec=pipe.adaptive.codec
    rng=np.random.default_rng(7384)
    meta=dict(wide_codes=wide,codec='zlib',level=2)
    for n in (1,7,8,9,63,64,65,46080):
        a=rng.integers(0,peak+1,size=n,dtype=np.int64 if wide else np.uint32)
        a[::3]=0
        a[-1]=peak
        actual=codec._pack(a,meta)
        assert actual==reference_pack(a,meta)
        if peak:
            np.testing.assert_array_equal(codec._expand(*actual,n,meta),a)


@pytest.fixture
def root(monkeypatch):
    # Exercise page boundaries and spill on tiny inputs.
    monkeypatch.setattr(pipe, '_PAGE', 4096)
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as folder:
        yield Path(folder)


def tau(j):
    return DT * (j - j*j / 128)


def state(j):
    rng = np.random.default_rng(1300+j)
    return dict(metric=rng.normal(0., .001, (20, *SHAPE)),
                material=rng.normal(size=(12, 2, 3, 4)),
                exterior=rng.normal(0., .001, (20, 27)))


def accepted_fields(j):
    # The host metric may already contain a rejected attempt. The archive
    # must recover the precise accepted metric from the dyadic carry.
    data = state(j)
    del data['metric']
    return data


@contextmanager
def segment(path, first=0, last=8, window=8, every=0, cap=4096, budget=2**30):
    axes = [np.linspace(-1, 1, n).tolist() for n in SHAPE[:2]]
    info = dict(model='pipeline-test', axes_xy=axes, D=34.9, smart_time=True,
                material_shape=[2, 3, 4], stage_bytes=cap,
                clock=dict(step=first, tau=tau(first), nominal=DT),
                origin=[tau(first), -1., -1., 0.], spacing=[DT, .2, .2, 1.],
                times=[tau(first)], next_dt=tau(first+1)-tau(first))
    with pipe.adaptive.AdaptiveArchive(path, first, last-first, pipeline=True,
            workers=2, fingerprint=True, window=window, checkpoint_every=every,
            budget=budget) as archive:
        with archive.segment(info, first, last-first) as part:
            part.window_cap = window
            yield part
    assert archive.bytes == sum(p.stat().st_size for p in path.rglob('*') if p.is_file())
    assert not list(path.rglob('*.part'))


def submit(part, j, *, bad=False, finish=False):
    data = state(j)
    if bad:
        data['metric'][0, 0, 0, 0] = np.nan
    clock = dict(times=[tau(k) for k in range(part.first, j+1)], next_dt=tau(j+1)-tau(j))
    diag = dict(subcycle_midpoint=False, nested=[j])
    part.submit(j, data['metric'], data['material'], data['exterior'], diag, clock, finish)
    # A solver immediately reuses these arrays and mutates its physical clock.
    for a in data.values():
        a.fill(np.nan)
    diag['nested'].clear()
    clock['times'].clear()


def verify_restart(path, j):
    step, info, saved = pipe.adaptive.load_checkpoint(path)
    assert step == j
    assert info['times'][-1] == tau(j)
    assert info['next_dt'] == tau(j+1)-tau(j)
    for key, value in state(j).items():
        np.testing.assert_array_equal(saved[key], value)


def verify_reverse(path, last):
    with pipe.adaptive.ArchiveReader(path, capacity=1) as reader:
        assert (reader.first, reader.last) == (0, last)
        np.testing.assert_array_equal(reader.knots, [tau(j) for j in range(last+1)])
        for j in reversed(range(last+1)):
            error = abs(reader.frame(j) - state(j)['metric'])
            assert error[:10].max() <= 1.e-7
            assert error[10:].max() <= 1.e-5


def test_immutable_and_overlapping(root, monkeypatch):
    # Stall publication of the first shard. The subsequent frame must
    # complete real compression before we allow that write to proceed.
    entered, release, ready = Event(), Event(), Event()
    publish = pipe.sequential_io.publish

    def stall(path, size, chunks):
        if path.suffix == '.g4c' and not entered.is_set():
            entered.set()
            assert release.wait(30), 'disk wait timed out'
        return publish(path, size, chunks)

    monkeypatch.setattr(pipe.sequential_io, 'publish', stall)
    with segment(root, last=4, window=2, every=2, cap=2**20) as part:
        pack = part._pack

        def delayed(*args):
            assert ready.wait(30)
            return pack(*args)

        monkeypatch.setattr(part, '_pack', delayed)
        try:
            submit(part, 0)
            ready.set()  # Even the initial snapshot is read after mutation.
            submit(part, 1)
            submit(part, 2)
            assert entered.wait(30)
            assert not list(part.root.glob('metric_*.g4c'))
            assert len((part.root/'steps.jsonl').read_bytes().splitlines()) == 3
            assert pipe.ext.SegmentIndex(part.root).read(2).shape == (20, 27)
            submit(part, 3)
            part._encoding.result(timeout=15)
            assert part.expected == 4 and not part._writing.done()
        finally:
            ready.set()
            release.set()
        submit(part, 4)
    assert part.owner.pipeline_stats['spilled_bytes'] == 0
    verify_reverse(root, 4)
    for j in (0, 2, 4):
        verify_restart(root/f'checkpoint_{j:012d}.npz', j)
    rows = [json.loads(s) for s in (part.root/'steps.jsonl').read_bytes().splitlines()]
    assert [row['step'] for row in rows] == list(range(5))
    for j, row in enumerate(rows):
        d = row['diagnostics']
        assert d['nested'] == [j] and row['fp64_crc32'] == zlib.crc32(state(j)['metric'])
        values = pipe.ext.read_at(part.root/d['exterior'], j, d['exterior_offset'], d['exterior_bytes'])
        err = abs(values - state(j)['exterior'])
        assert err[:10].max() <= 1.e-7 and err[10:].max() <= 1.e-5


@pytest.mark.parametrize('cut,cap,widths', [(0, 0, []), (4, 0, []),
                                            (5, 8192, [4, 1]), (7, 0, [4, 2, 1])])
def test_abort_and_reverse_across_restart(root, cut, cap, widths):
    with segment(root/'prefix', cap=cap, every=4 if cut == 4 else 0) as part:
        for j in range(cut+1):
            submit(part, j)
        record = part.abort(lambda: accepted_fields(cut), reason=dict(attempted_step=cut+1))
    assert json.loads((part.root/'abort.json').read_bytes()) == record
    assert record['checkpoint_only'] == (cut == 0)
    assert [int(Path(p).stem.split('_')[-1]) for p in record['sealed']] == widths
    assert part.owner.pipeline_stats['spilled_bytes'] > 0
    verify_restart(root/'prefix', cut)
    verify_reverse(root/'prefix', cut)
    if cut:
        with segment(root/'branch', first=cut, last=10) as resumed:
            for j in range(cut, 11):
                submit(resumed, j)
        verify_reverse([root/'prefix', root/'branch'], 10)


def test_early_finish_seals_without_abort(root):
    with segment(root, cap=8192) as part:
        for j in range(7):
            submit(part, j, finish=j == 6)
    rows = (part.root/'steps.jsonl').read_bytes().splitlines()
    final = json.loads(rows[-1])
    assert len(rows) == 7 and final['early_finish']
    assert len(final['sealed']) == 2 and not (part.root/'abort.json').exists()
    verify_restart(root, 6)
    verify_reverse(root, 6)


@pytest.mark.parametrize('cap,accepted', [(0, 0), (8 << 20, 1)])
def test_near_limit_keeps_a_recoverable_prefix(root, cap, accepted):
    # The budget suffices for one extra frame only when staging is in RAM.
    # The spill file and the final preallocated file coexist at publication.
    need = dict(shape=SHAPE, external=pipe.ext.bound(27), checkpoint=80000)
    with segment(root, budget=5 << 20, cap=cap) as part:
        submit(part, 0)
        j = 0
        while part.room(need):
            j += 1
            assert j <= accepted
            submit(part, j)
        assert j == accepted
        part.abort(lambda: accepted_fields(j), reason='disk reserve')
    assert part.owner.bytes <= part.owner.budget
    verify_restart(root, j)
    verify_reverse(root, j)


def test_disk_failure_keeps_previous_window(root, monkeypatch):
    publish = pipe.sequential_io.publish

    def fail(path, size, chunks):
        if path.name == 'metric_000000000002_2.g4c':
            raise OSError('simulated publication failure')
        return publish(path, size, chunks)

    monkeypatch.setattr(pipe.sequential_io, 'publish', fail)
    with pytest.raises(OSError, match='simulated publication failure'):
        with segment(root, last=4, window=2, every=2, cap=0) as part:
            for j in range(5):
                submit(part, j)
    assert not list(root.rglob('*.part'))
    verify_restart(root, 2)
    verify_reverse(root, 2)


def test_encoder_failure_reaches_producer(root):
    with pytest.raises(ValueError, match='nonfinite field'):
        with segment(root, cap=0) as part:
            submit(part, 0)
            submit(part, 1, bad=True)
            submit(part, 2)
            pytest.fail('failed compression was ignored')
    assert not list(root.rglob('*.g4c'))
    verify_restart(root, 0)
