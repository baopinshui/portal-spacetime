"""GPU integration: the I/O path must have no feedback on the clock or state."""
import json
import numpy as np
import production as pr
from adaptive_io import ArchiveReader,load_checkpoint


def test_resumed_variable_clock_and_mesh_changes(tmp_path,monkeypatch):
    c=pr.Config(sx=16,sy=16,nz=12,dt=.0056,radius_m=2.,a_m=.3,amp=.001)
    p=pr.Policy(epoch=12)
    kw=dict(rim_planes=0,raw=False,window=8,checkpoint_every=10,check_every=8,
            fingerprint=True,stride=3,tol=1.e-8)
    monkeypatch.setattr(pr.control,'choose_dt',lambda dt,*args:dt*.973)
    a,b=tmp_path/'legacy',tmp_path/'pipeline'
    for path in (a,b):
        result=pr.evolve(c,p,path,23,pipeline=path==b,**kw)
        assert result['last']==23 and not list(path.rglob('*.part'))
        assert result['archive_bytes']==sum(f.stat().st_size for f in path.rglob('*') if f.is_file())
    assert result['pipeline']['submitted']==25  # shared regrid point
    assert result['pipeline']['spilled_bytes']==0
    def rows(path):
        for file in sorted(path.glob('segment_*/steps.jsonl')):
            for line in file.read_text(encoding='utf8').splitlines():
                row=json.loads(line)
                yield row['step'],row['tau'],row['fp64_crc32']
    assert list(rows(a))==list(rows(b))
    with ArchiveReader(a) as ra,ArchiveReader(b) as rb:
        assert ra.last==rb.last and np.ptp(np.diff(rb.knots))>1.e-5
        for i in range(ra.last+1):
            np.testing.assert_array_equal(ra.frame(i),rb.frame(i))
    for checkpoint in a.glob('checkpoint_*.npz'):
        step,info,state=load_checkpoint(checkpoint)
        step1,info1,state1=load_checkpoint(b/checkpoint.name)
        assert step==step1 and info['times']==info1['times']
        for name in state:np.testing.assert_array_equal(state[name],state1[name])
    # Join a synchronous prefix and a new pipeline branch at a scheduled checkpoint.
    branch=tmp_path/'branch'
    restart=load_checkpoint(a/'checkpoint_000000000010.npz')
    pr.evolve(c,p,branch,13,restart=restart,pipeline=True,**kw)
    with ArchiveReader([a,branch]) as chain,ArchiveReader(b) as rb:
        np.testing.assert_array_equal(rb.knots,chain.knots)
        np.testing.assert_array_equal(rb.frame(23),chain.frame(23))
        assert np.isfinite(chain.at(np.mean(chain.knots[9:11]),[0,0,0])).all()
