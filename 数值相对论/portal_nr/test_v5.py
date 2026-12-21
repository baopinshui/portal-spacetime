"""End-to-end driver, transfer and clock regressions. Uses temporary output only."""
import json
import numpy as np
import pytest
import adaptive, blocks, cartesian, control, exterior, production, subcycle
from solver import Config,Solver
from adaptive_io import ArchiveReader,load_checkpoint


def model():
    c=Config(sx=12,sy=12,nz=12,amp=0.,radius_m=1.2,dt=.004)
    p=adaptive.Policy(epoch=8)
    q=adaptive.build(c,p,smart=True)
    q.adapt(*[adaptive._grow(ref,h,q.D,n,7.95,p) for n,(ref,h) in
              enumerate(((q.rx,q.dx),(q.ry,q.dy)))])
    q.info['atlas']=blocks.layout(q)
    return q


def test_front_and_disk():
    q=model()
    spec=q.info['atlas']
    l=blocks.Level(spec,q.D)
    a,b,miss,_,_=l.halo()
    src,ra=l.positions(a)
    dst,rb=l.positions(b)
    assert np.array_equal(ra,rb) and np.array_equal(src,dst)
    assert np.any(l.keys[b//l.w**3,0]!=l.keys[a//l.w**3,0])
    _,r=l.positions(miss)
    assert (np.hypot(np.hypot(*r[:,:2].T)-q.D,r[:,2])>=spec['front']).all()
    # A remote high-curvature patch refines, then coarsens when it resolves.
    values=np.zeros((20,blocks.size(spec)))
    assert len(spec['fine'])
    target=[0,0,0,1]
    k=spec['base'].index(target)
    assert target not in spec['fine']
    values[3,k*l.n**3+8]=.01
    new=blocks.layout(q,spec,values)
    assert target in new['fine']
    clear=blocks.layout(q,new,np.zeros((20,blocks.size(new))))
    assert target not in clear['fine']
    q.info['exterior_until']=28.
    larger=blocks.layout(q,clear,np.zeros((20,blocks.size(clear))))
    assert larger['front']>spec['front'] and len(larger['base'])>len(spec['base'])


def test_control():
    assert control.choose_dt(.0014,.0056,.128,.424,.328)==pytest.approx(.001484)
    assert control.choose_dt(.002,.0056,.125,.59,.52)==pytest.approx(.002*.44/.52)
    assert control.choose_dt(.002,.0056,.125,.59,.29)==pytest.approx(.002*.56/.59)
    with pytest.raises(FloatingPointError):control.choose_dt(.002,.0056,.125,np.nan,.32)


@pytest.mark.parametrize('resume',[False,True])
def test_sync_probe_rescales_both_cones_before_rk(resume):
    c=Config(sx=12,sy=12,nz=12,amp=.001,dt=.008)
    q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True)
    s=Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)
    local=subcycle.Subcycle(s,adaptive_cfl=True)
    # Model a stale incoming proposal, with both CFL numbers above .65.
    # This state is admissible at the true dt, including after a restart.
    s.dt=q.dt=.25
    local.stage(check=True)
    s._check('synchronized probe')
    assert min(float(s.monitor[1].max().get()),float(s.buf[48].max().get()))>.65
    with pytest.raises(RuntimeError,match='control.prepare'):local.evolve(prepared=True)
    with pytest.raises(RuntimeError,match='control.prepare'):s.evolve(prepared=True)
    d={}
    control.prepare(local,d,resume)
    assert 0.<s.dt<=c.dt and s.dt==q.dt==d['next_dt']
    assert max(float(s.monitor[1].max().get()),float(s.buf[48].max().get()))<=.56
    # The rescaled first RHS should match direct preparation at the new h.
    g,m=s.Gacc.get(),s.Macc.get()
    local.stage(check=True)
    s._check('short step')
    np.testing.assert_allclose(s.Gacc.get(),g,rtol=3.e-14,atol=1.e-14)
    np.testing.assert_allclose(s.Macc.get(),m,rtol=3.e-14,atol=1.e-14)
    control.prepare(local,{},resume)
    local.evolve(prepared=True,pair=False)
    assert s.step==1
    # Fixed or already-committed stages still fail on the same proposal.
    s.dt=q.dt=.25
    s.stage(-5./9)
    with pytest.raises(FloatingPointError,match='CFL'):s._check('committed')


def test_cartesian_cfl_limits_step():
    q=model()
    s=Solver(q.c,mesh=q,causal=True,cut=True)
    ext=exterior.Exterior(s)
    local=subcycle.Subcycle(s,ext,adaptive_cfl=True)
    local.stage()
    s._check('static atlas')
    assert local.exterior_rate==pytest.approx(np.sqrt(3.)/ext.layers[-1].l.h)
    # Highly stretched time at one live coarse Cartesian node. The spatial
    # metric is still exactly Euclidean. Do not evolve the manufactured data.
    coarse=ext.layers[0]
    lapse=300.
    a=coarse.u[0].get()
    a[int(coarse.site.get()[0])]=1.-lapse**2
    coarse.u[0].set(a)
    local.stage()
    s._check('variable lapse')
    d={}
    control.prepare(local,d)
    rate=lapse*np.sqrt(3.)/coarse.l.h
    assert d['exterior_courant']==pytest.approx(rate*d['step_dt'])
    assert d['exterior_courant']>.65
    assert rate*s.dt==pytest.approx(.44)


@pytest.mark.parametrize('pipeline',[False,True])
def test_v6_coordinate_stop(tmp_path,pipeline):
    # The target lies inside a potential two-step pair and a compression window.
    # A paired RK step must have room for the two-cell shift stencil.
    c=Config(sx=32,sy=32,nz=12,dt=.0056,pad=3.,radius_m=2.,a_m=.3,amp=.001)
    p=adaptive.Policy(epoch=16)
    h=2*c.a_m/np.pi
    target=3.25*c.dt*h
    out=production.evolve(c,p,tmp_path,None,stop_t=target,rim_planes=24,
                          check_every=8,window=8,checkpoint_every=32,raw=False,pipeline=pipeline)
    assert out['stop']=='target time' and out['t']==pytest.approx(target)
    step,info,state=load_checkpoint(tmp_path)
    assert step==out['last']==4 and info['restart_phase']=='synchronized'
    rows=[json.loads(line) for line in (tmp_path/'segment_000000000000'/'steps.jsonl').read_text().splitlines()]
    assert rows[1]['diagnostics']['subcycle_midpoint']
    assert rows[-1]['diagnostics']['step_dt']==pytest.approx(.25*c.dt)
    assert 'constraint_rms' in rows[-1]['diagnostics']
    with ArchiveReader(tmp_path) as reader:
        assert reader.last==step and reader.time_at(step)==target/h
        assert np.max(abs(reader.frame(step)[:10]-state['metric'][:10]))<=1.e-7
    assert not list(tmp_path.rglob('*.part'))


def test_static_late_time_epoch(tmp_path):
    # Manufacture a fully covered, exact equilibrium at tau=24. Neither
    # advance from the origin nor assume a perturbation has survived until then.
    c=Config(sx=12,sy=12,nz=12,amp=0.,radius_m=1.2,dt=.004)
    p=adaptive.Policy(epoch=2)
    start=6000
    with pytest.raises(ValueError,match='larger chart'):adaptive.build(c,p,start)
    q=adaptive.build(c,p,start,smart=True)
    d=blocks.layout(q)
    q.info.update(model=production.CAUSAL_MODEL,atlas=d)
    a=dict(metric=np.zeros((20,*q.shape)),material=np.zeros((6,2,*q.body)),
           exterior=np.zeros((20,blocks.size(d))))
    out=production.evolve(c,p,tmp_path,4,restart=(start,q.info,a),raw=False,
                          window=2,checkpoint_every=4,tol=1.e-8)
    assert out['last']==start+4 and out['tau']==pytest.approx(24.016)
    _,info,state=load_checkpoint(tmp_path)
    assert info['atlas']['front']>d['front']
    assert max(abs(v).max() for v in state.values())<1.e-12
    with ArchiveReader(tmp_path) as r:
        assert r.starts==(start,start+2)
        np.testing.assert_allclose(r.knots,24.+np.arange(5)*c.dt,atol=1.e-13)


@pytest.mark.parametrize('raw',[False,True])
def test_nonuniform_archive_and_resume(tmp_path,monkeypatch,raw):
    c=Config(sx=12,sy=12,nz=12,dt=.01,amp=.001)
    p=adaptive.Policy(epoch=32)
    opts=dict(checkpoint_every=4,check_every=4,raw=raw,window=4,tol=1.e-8)
    monkeypatch.setattr(control,'choose_dt',lambda dt,*args:dt*.973)
    a,b=tmp_path/'a',tmp_path/'b'
    production.evolve(c,p,a,8,v5=True,**opts)
    step,info,state=load_checkpoint(a/'checkpoint_000000000004.npz')
    production.evolve(c,p,b,4,restart=(step,info,state),**opts)
    _,last,end=load_checkpoint(a)
    _,tail,replayed=load_checkpoint(b)
    assert last['times'][4:]==tail['times']
    for k in end:np.testing.assert_allclose(end[k],replayed[k],atol=2.e-14,rtol=1.e-13)
    with ArchiveReader([a,b]) as r:
        assert len(r.knots)==9 and np.ptp(np.diff(r.knots))>.0001
        rows=(a/'segment_000000000000'/'steps.jsonl').read_text().splitlines()
        np.testing.assert_array_equal(r.knots,[json.loads(l)['tau'] for l in rows])
        assert np.isfinite(r.at(np.mean(r.knots[3:5]),[0,0,0])).all()
        actual=r.frame(8)
        assert np.max(abs(end['metric'][:10]-actual[:10]))<=1.e-8
        assert np.max(abs(end['metric'][10:]-actual[10:]))<=1.e-6


@pytest.mark.parametrize('pipeline',[False,True])
def test_wide_rim_handoff_and_target(tmp_path,pipeline):
    """Cross the wide-rim handoff, seal a short tail, and read both sheets."""
    import atlas_replay
    c=Config(sx=64,sy=64,nz=12,radius_m=2.,a_m=.3,dt=.0056,amp=0.)
    p=adaptive.Policy(epoch=128)
    q=adaptive.build(c,p,510,rim_planes=24)
    assert q.info['exterior_until']<q.info['atlas_handoff']
    q.info['model']=production.CAUSAL_MODEL
    state=dict(metric=np.zeros((20,*q.shape)),material=np.zeros((6,2,*q.body)))
    stop_t=513.25*c.dt*q.h
    out=production.evolve(c,p,tmp_path,None,restart=(510,q.info,state),
                          stop_t=stop_t,window=4,raw=False,tol=1.e-8,pipeline=pipeline)
    assert out['stop']=='target time' and out['last']==514
    step,info,tail=load_checkpoint(tmp_path)
    assert info['atlas']['cut']==4 and info['atlas']['h']==1
    assert info['clearance']>info['atlas']['cut']+info['atlas']['h']
    assert info['restart_phase']=='synchronized'
    assert max(abs(v).max() for v in tail.values())<1.e-12
    with atlas_replay.Spacetime(tmp_path) as st:
        assert st.t_max==stop_t/q.h
        for sheet in (0,1):
            assert np.isfinite(st.cartesian_at(st.t_max,sheet,q.D+4.5,.1,.2)).all()
    # All planned horizons through t=1.5 must fit the certified collar.
    for j in range(512,1536,128):
        mesh=adaptive.build(c,p,j,rim_planes=24)
        assert mesh.x[-1]==info['axes_xy'][0][-1] and mesh.y[-1]==info['axes_xy'][1][-1]
        control.plan(mesh,None,None,0,j,mesh.info['epoch_stop'])
        assert mesh.info['atlas']['front']>mesh.info['exterior_until']+np.pi/2


def test_vacuum_gpu():
    q=model()
    s=Solver(q.c,mesh=q,causal=True,cut=True)
    ext=exterior.Exterior(s)
    local=subcycle.Subcycle(s,ext)
    local.stage(check=True)
    for j in range(2):
        local.evolve(prepared=True,pair=ext.pair_safe)
        local.stage(check=True)
        arr,d=ext.snapshot(s,local.pending)
        assert d['guard_peak']==0 and abs(arr).max()<1.e-13
    # A Cartesian perturbation outside the inner fringe drives the collar.
    for patch in ext.layers:
        l=patch.l
        sheet,r=l.positions(l.interior)
        R=np.hypot(np.hypot(r[:,0],r[:,1])-q.D,r[:,2])
        data=np.zeros(l.N)
        data[l.interior]=np.where((R<15.)&(sheet==0),1.e-4,0.)
        patch.u[0].set(data)
    ext.exchange()
    assert s.U[0,-1,q.ny//2,0].get()==pytest.approx(.0001,rel=1.e-8)
    assert abs(s.U[0,0,q.ny//2,0].get())<1.e-14
    # A non-constant Cartesian signal must evolve with the full vacuum kernel.
    local.stage(check=True)
    local.evolve(prepared=True,pair=False)
    local.stage(check=True)
    arr,d=ext.snapshot(s,False)
    assert np.isfinite(arr).all() and abs(arr[10]).max()>1.e-9
    assert d['guard_peak']<q.info['policy']['edge_tol']
    restore=exterior.Exterior(s,q.info['atlas'],arr)
    again,_=restore.snapshot(s,False)
    np.testing.assert_array_equal(arr,again)
