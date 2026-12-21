"""Fixed-label transfer at a v7 mesh change. Requires CUDA."""
import numpy as np
import pytest

import adaptive,adaptive_io,ale,production,rim_momentum
from solver import Config,Solver
from test_adm_transfer import Action


def _data(step=4):
    c=Config(sx=12,sy=14,nz=12,mode=0,amp=0.,dt=.001)
    p=adaptive.Policy(epoch=4)
    q=adaptive.build(c,p,rim_planes=8,face_batch=4)
    q.info.update(times=[i*c.dt for i in range(step+1)],restart_phase='synchronized',
                  next_dt=c.dt,model=production.CAUSAL_MODEL)
    q.info['ale_axes']=[(a+.02*np.sin(2.*a)).tolist() for a in (q.rx,q.ry)]
    rng=np.random.default_rng(7421)
    f=np.zeros((20,*q.shape))
    f[:,q.ox:-q.ox,q.oy:-q.oy]=rng.normal(0.,.002,(20,*q.body))
    m=np.zeros((6,2,*q.body))
    m[0]=.58*q.dx
    m[1]=-.57*q.dy
    m[2]=.13*q.dz
    m[3:]=rng.normal(0.,.02,m[3:].shape)
    return c,p,q,dict(metric=f,material=m)


def _canonical(s):
    a=Action(s)
    u,v=np.split(s.M.get().reshape(6,-1).T,2,axis=1)
    g,=a.metric(u,s.U[:10].get())
    return np.array([a.value(g,u,v+1.e-24j*axis).imag/1.e-24 for axis in np.eye(3)])


def test_transport_at_intersecting_planes():
    c,p,q,state=_data()
    before=Solver(c,state,4,mesh=q,cut=True,causal=True,warn_surface=True)
    before.stage(check=True,measure_cfl=True)
    before._check('old material samples')
    live=rim_momentum.capture(before)
    target=_canonical(before)
    del before
    r=adaptive.build(c,p,4,q.info,state['metric'],material=state['material'],face_batch=4)
    assert r.info['rim']['added']==[2,2]
    restored=rim_momentum.checkpoint(r,q.info,state)
    for x,y in zip(live,restored):
        np.testing.assert_allclose(x,y,atol=5.e-13,rtol=1.e-13)
    moved=adaptive.remap(state,q.info,r)
    s=Solver(c,moved,4,mesh=r,cut=True,causal=True,warn_surface=True)
    production.initialize_rim(s,moved,q.info,restored)
    report=r.info['rim']['correction']['momentum']
    for phase in ('hermite','corrected'):
        assert report[phase]['max_scaled_defect']<1.e-10
        assert report[phase]['min_normal_margin']>0.
    np.testing.assert_array_equal(s.M.get(),moved['material'])
    np.testing.assert_array_equal(moved['material'][:3],state['material'][:3])
    assert np.max(abs(moved['material'][3:]-state['material'][3:]))>1.e-8
    np.testing.assert_allclose(_canonical(s),target,atol=3.e-11,rtol=3.e-11)
    r.info['ale_axes']=[q.rx.tolist(),q.ry.tolist()]
    with pytest.raises(ValueError,match='labels changed'):
        production.initialize_rim(s,moved,q.info,live)


def test_rezone_follows_both_metric_updates(tmp_path,monkeypatch):
    c,p,q,state=_data(step=3)
    checked=[]
    rezone=ale.rezone_state
    def audit(mesh,current,**kwargs):
        assert mesh.info['rim']['correction']['momentum']['corrected']['min_normal_margin']>0.
        checked.append(mesh.info['clock']['step'])
        return rezone(mesh,current,**kwargs)
    monkeypatch.setattr(ale,'rezone_state',audit)
    out=production.evolve(c,p,tmp_path,2,restart=(3,q.info,state),v7=True,
                          raw=False,window=2,project_every=0,checkpoint_every=2,
                          warn_surface=True,reserve=0)
    assert out['last']==5 and checked==[4]


def test_v6_to_v7_archive_join(tmp_path):
    c,p,q,state=_data(step=2)
    q.info.pop('adm_transfer')
    q.info['rim'].pop('face_batch')
    src,dst=tmp_path/'v6',tmp_path/'v7'
    opts=dict(raw=False,window=1,checkpoint_every=1,project_every=0,
              warn_surface=True,reserve=0)
    production.evolve(c,p,src,1,restart=(2,q.info,state),rim_planes=8,**opts)
    restart=adaptive_io.load_checkpoint(src)
    _,old,donor=restart
    production.evolve(c,p,dst,1,restart=restart,v7=True,face_batch=4,**opts)
    _,new,data=adaptive_io.load_checkpoint(dst/'checkpoint_000000000003.npz')
    a,b=donor['material'],data['material']
    assert not np.array_equal(a[3:],b[3:])
    with adaptive_io.ArchiveReader([src,dst]) as reader:
        assert reader.first==2 and reader.last==4
    for i in (0,3):
        changed=b.copy()
        changed[i,0,0,0,0]+=.0001
        assert not adaptive_io._retargeted_velocity(old,new,a,changed)
