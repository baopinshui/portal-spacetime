"""On-disk tests of the streaming history conversion. No CUDA context."""
from pathlib import Path
import json
import numpy as np
import pytest
from adaptive_io import AdaptiveArchive,ArchiveReader,Spacetime,load_checkpoint,time_at
import pack_history as pack


def _sample(root):
    shape=(20,27,15,17)
    axes=[np.linspace(-2.,2.,n).tolist() for n in shape[1:3]]
    info=dict(model='test',D=35.,origin=[0.,-2.,-2.,0.],axes_xy=axes,
              spacing=[.0056,.15,.28,2*np.pi*35/17],clock=dict(step=0,tau=0.,nominal=.0056))
    rng=np.random.default_rng(1099)
    frames=rng.normal(0.,.001,size=(19,*shape))
    frames[:,0,:3]=rng.normal(0.,3.,frames[:,0,:3].shape)
    frames[:,:,12:14]=0.
    with AdaptiveArchive(root,0,18,raw=True,checkpoint_every=8,fingerprint=True) as a:
        for start,end in ((0,13),(13,18)):
            if start:
                tau=time_at(info,start)
                info=dict(info,clock=dict(step=start,tau=tau,nominal=.0056),
                          origin=[tau-start*.0028,-2.,-2.,0.],spacing=[.0028,*info['spacing'][1:]])
            with a.segment(info,start,18-start) as b:
                for j in range(start,end+1):
                    b.push(j,frames[j],lambda:dict(metric=frames[j],material=np.arange(5.)),{},
                           halve=j==13 and not start)
    return frames


def _check(root,frames):
    with ArchiveReader(root) as r:
        assert r.last==18 and r.first==0
        for j,orig in enumerate(frames):
            diff=abs(r.frame(j)-orig)
            assert diff[:10].max()<1.e-8 and diff[10:].max()<1.e-6
    with Spacetime(root) as st:
        ray=st.backtrace(st.t_max,(0.,0.,0.),(1.,0.,0.),substeps=1)
        assert np.isfinite(ray.frequency).all()
        return ray


def test_conversion_across_cut_and_resume(tmp_path):
    frames=_sample(tmp_path)
    initial=_check(tmp_path,frames)
    originals={p.name:p.read_bytes() for p in tmp_path.glob('checkpoint_*')}
    sizes=sum(p.stat().st_size for p in tmp_path.glob('segment_*/metric_*.npy'))
    def stop(status):
        assert status['through']==8
        raise InterruptedError
    with pytest.raises(InterruptedError):
        pack.convert(tmp_path,reserve=0,after_window=stop,band_tiles=1)
    seg=tmp_path/'segment_000000000000'
    assert not (seg/'metric_000000000007.npy').exists() and (seg/'metric_000000000008.npy').exists()
    _check(tmp_path,frames)
    result=pack.convert(tmp_path,reserve=0,band_tiles=1)
    assert result['complete'] and result['retired_bytes']==sizes and result['through']==18
    assert not list(tmp_path.glob('segment_*/metric_*.npy'))
    assert result==pack.convert(tmp_path,reserve=0)
    assert originals=={p.name:p.read_bytes() for p in tmp_path.glob('checkpoint_*')}
    assert load_checkpoint(tmp_path)[0]==18
    final=_check(tmp_path,frames)
    np.testing.assert_array_equal(initial.tau,final.tau)
    assert max(abs(initial.frequency-final.frequency))<1.e-6
    assert not json.loads((tmp_path/'run.json').read_bytes())['raw']


@pytest.mark.parametrize('case',['raw','packed','after_publish','swapped_input'])
def test_no_release_on_error(tmp_path,monkeypatch,case):
    _sample(tmp_path)
    folder=tmp_path/'segment_000000000000'
    src=folder/'metric_000000000005.npy'
    def damage(path):
        with path.open('r+b') as f:
            f.seek(-8,2)
            b=f.read(1)
            f.seek(-8,2)
            f.write(bytes([b[0]^1]))
    if case=='raw':damage(src)
    if case=='packed':
        original=pack._append_band
        def corrupt(out,*args):
            result=original(out,*args)
            damage(Path(out.name))
            return result
        monkeypatch.setattr(pack,'_append_band',corrupt)
    if case=='after_publish':
        original=pack._verify_file
        def corrupt(path,*args):
            damage(path)
            return original(path,*args)
        monkeypatch.setattr(pack,'_verify_file',corrupt)
    if case=='swapped_input':
        original=pack._verify_file
        def change(path,*args):
            original(path,*args)
            # Any change in the snapshot must block the entire window.
            src.rename(src.with_suffix('.moved'))
            src.write_bytes(src.with_suffix('.moved').read_bytes())
        monkeypatch.setattr(pack,'_verify_file',change)
    with pytest.raises(ValueError):
        pack.convert(tmp_path,reserve=0)
    assert len(list(folder.glob('metric_*.npy')))==14
