"""Round-trip and interrupted overwrite checks for laboratory patch restarts."""
from dataclasses import asdict
import json
import numpy as np
import pytest

if __package__:
    from . import impact_io as io
else:
    import impact_io as io


def _sample():
    pair=io.Pair()
    mesh=io.Mesh(positive=4,negative=2,layers=5)
    shape=(5,7,9)
    config=dict(pair=asdict(pair),mesh=asdict(mesh),shape=list(shape),origin=[-.1,1.5,-.2],
                label='测试断点',fingerprint='older revision')
    rng=np.random.default_rng(67)
    state=tuple(rng.normal(size=s+(k,)) for s,k in
                ((shape+(4,),4),)*2+((mesh.shape,3),)*2)
    state[0].flat[:3]=[-0.,np.nextafter(0.,1.),1.e-257]
    face=rng.normal(size=mesh.surface+(3,))
    return config,np.nextafter(-.001,-np.inf),7,state,face


def test_round_trip_preserves_clock_momentum_and_face(tmp_path):
    path=tmp_path/'子目录'/'当前.npz'
    config,t,step,state,face=_sample()
    io.save(path,config,t,step,state,face)
    c,y,n,u,f=io.load(path)
    assert c==config and t==y and n==step and isinstance(u,tuple)
    for a,b in zip((*state,face),(*u,f)):
        assert a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes()
    io.save(path,c,.003,n+1,u,f)
    assert io.load(path)[1:3]==(.003,n+1)
    assert list(path.parent.iterdir())==[path]


def test_conserved_density_has_its_own_shape_and_flag(tmp_path):
    path=tmp_path/'conserved.npz'
    cfg,t,n,state,face=_sample()
    conf={**cfg,'conservative':True}
    density=np.arange(state[0].size//4,dtype=float).reshape(state[0].shape[:-1])
    io.save(path,conf,t,n,(*state,density),face)
    c,_,_,loaded,_=io.load(path)
    assert c==conf and len(loaded)==5
    np.testing.assert_array_equal(loaded[4],density)
    for invalid,arrays in ((cfg,(*state,density)),(conf,state),(conf,(*state,density[...,0]))):
        with pytest.raises(ValueError):
            io.save(path,invalid,t,n,arrays,face)
    assert io.load(path)[0]==conf
    comp={**conf,'compatible':True}
    stress=density[...,:3].copy()
    io.save(path,comp,t,n,(*state,density,stress),face)
    c,_,_,loaded,_=io.load(path)
    assert c==comp and len(loaded)==6
    np.testing.assert_array_equal(loaded[5],stress)
    for invalid,arrays in ((comp,(*state,density)),(comp,(*state,density,density)),
                           ({**cfg,'compatible':True},(*state,stress))):
        with pytest.raises(ValueError):
            io.save(path,invalid,t,n,arrays,face)


@pytest.mark.parametrize('where',['fsync','replace'])
def test_interrupted_publication_preserves_checkpoint(tmp_path,monkeypatch,where):
    path=tmp_path/'current.npz'
    config,t,n,state,face=_sample()
    io.save(path,config,t,n,state,face)
    before=path.read_bytes()
    def fail(*args):
        raise OSError('injected error')
    with monkeypatch.context() as ctx:
        ctx.setattr(io.os,where,fail)
        with pytest.raises(OSError,match='injected'):
            io.save(path,config,t+.003,n+1,state,face)
    assert path.read_bytes()==before and list(tmp_path.iterdir())==[path]


def test_invalid_save_and_corrupt_members(tmp_path):
    path=tmp_path/'current.npz'
    config,t,n,state,face=_sample()
    for args in ((config,t,-1,state,face),(config,np.nan,n,state,face),
                 (config,t,n,state,face[:1]),(config,t,n,state,face.astype('f4')),
                 (config,t,n,state[::-1],face),(config,t,n,state,face*np.inf)):
        with pytest.raises(ValueError):
            io.save(path,*args)
    assert not path.exists()
    io.save(path,config,t,n,state,face)
    with np.load(path,allow_pickle=False) as z:
        original=dict(z)
    for change in ('nan','shape','dtype','missing','config','manifest'):
        data=original.copy()
        if change=='nan':
            data['momentum']=np.full(state[-1].shape,np.nan)
        elif change=='shape':
            data['ut']=state[1][:-1]
        elif change=='dtype':
            data['face']=face.astype('f4')
        elif change=='missing':
            del data['displacement']
        else:
            meta=json.loads(data['manifest'].tobytes())
            if change=='config':
                meta['config']['mesh']['layers']+=1
            else:
                meta['arrays']['u']['dtype']='<f4'
            data['manifest']=np.frombuffer(json.dumps(meta).encode(),np.uint8)
        np.savez(path,**data)
        with pytest.raises(ValueError):
            io.load(path)
    path.write_bytes(path.read_bytes()[:-37])
    with pytest.raises(ValueError):
        io.load(path)


@pytest.mark.parametrize('mode',[{},dict(conservative=True),dict(compatible=True)])
def test_actual_collision_next_step_is_bitwise_reproducible(tmp_path,mode):
    if __package__:
        from .impact_solver import Collision
    else:
        from impact_solver import Collision
    s=Collision(**mode)
    s.advance(.00004)
    assert np.any(s.state[3]) and np.any(s.face)
    if mode:
        assert np.any(s.state[4])
    if mode.get('compatible'):
        assert np.any(s.state[5])
    path=tmp_path/'post_contact.npz'
    s.save(path)
    r=Collision.load(path)
    assert s.config==r.config and s.t==r.t and s.step==r.step
    assert s.advance(.00008)==r.advance(.00008)
    assert s.t==r.t and s.step==r.step
    for a,b in zip((*s.state,s.face),(*r.state,r.face)):
        assert a.tobytes()==b.tobytes()
