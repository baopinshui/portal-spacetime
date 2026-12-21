"""Coupled v7 verification, including CPU rezone and GPU time control."""
import json
import numpy as np
import pytest

import adaptive,ale,control,production,projection
from adaptive_io import ArchiveReader,load_checkpoint
from solver import Config,Solver


def test_scalar_budget():
    rng=np.random.default_rng(128)
    for h in (1.e-8,.001,.4,10.):
        a=rng.uniform(-.6,.6,100)
        g=rng.uniform(.01,10.,100)
        r=projection.scalar_relaxation(abs(a).max(),abs(g*a).max(),2.,h)
        assert 0<r<=1 and abs(g*np.expm1(r*a)).max()<=h*(1+1.e-14)


def test_moving_clock():
    c=Config(sx=12,sy=10,nz=12,amp=0.,dt=.004)
    q=adaptive.build(c,adaptive.Policy(epoch=16),face_batch=4)
    s=Solver(c,mesh=q,cut=True,causal=True,warn_surface=True)
    u=s.U.get()
    x,y,z=np.ix_(q.x,q.y,q.z/q.D)
    u[0]=.06*np.cos(y+z)
    u[1]=.09*np.cos(x-z)
    u[4]=.1*np.cos(x+y)
    u[5]=.05*np.sin(y)
    u[10]=.11*np.cos(y+z)
    s.U.set(u)
    m=s.M.get()
    x,y,z=np.ix_(q.rx,q.ry,q.z/q.D)
    m[0]=-.14*np.sin(2*x)
    m[2]=.21*np.cos(z)
    m[3]=.04*np.sin(z+x)
    m[5]=.08*np.sin(y)
    s.M.set(m)
    s.stage(check=True)
    s._check('prepared')
    b=s.buf.get()
    r=s.Macc.get()[3:]
    p=abs(s.dt*b[55]-2*(r*b[57:60]).sum(0))/b[42]
    a=np.zeros_like(p)
    for k,(i,j) in enumerate(zip(*np.triu_indices(3))):
        a+=r[i]*r[j]*b[60+k]*(1 if i==j else 2)
    a/=b[42]
    rate=control.clock_rate(s)
    assert (p/rate+a/rate**2).max()==pytest.approx(.5,abs=3.e-14)
    _,report=ale.rezone_state(q,dict(metric=u,material=m))
    assert report['old']['min_clock_sq']==pytest.approx(b[42].min(),abs=1.e-13)
    assert report['old']['min_det_map']==pytest.approx(b[41].min(),abs=1.e-13)


def test_clock_cancellation():
    c=Config(sx=12,sy=10,nz=12,amp=0.,dt=.004)
    q=adaptive.build(c,adaptive.Policy(epoch=16),face_batch=4)
    s=Solver(c,mesh=q,cut=True,causal=True,warn_surface=True)
    b=np.zeros(s.buf.shape)
    m=np.zeros(s.Macc.shape)
    b[42]=.75
    b[60]=b[63]=b[65]=1.
    b[57]=.5
    m[3]=s.dt*10.
    s.Macc.set(m)
    for slope in (10.,-10.,8.,12.):
        b[55]=slope
        s.buf.set(b)
        rate=control.clock_rate(s)
        dt=s.dt/rate
        assert abs(slope-10.)*dt+100.*dt**2==pytest.approx(.75/2)


def test_v7_pipeline(tmp_path):
    c=Config(sx=16,sy=16,nz=12,dt=.0056,amp=.008,radius_m=2.,a_m=.3)
    p=adaptive.Policy(epoch=8)
    a,b,d=(tmp_path/name for name in ('v6','v7','restart'))
    opts=dict(check_every=4,checkpoint_every=4,window=4,raw=False,tol=1.e-8,
              warn_surface=True,pipeline=True)
    production.evolve(c,p,a,2,rim_planes=0,**opts)
    production.evolve(c,p,b,8,restart=load_checkpoint(a),v7=True,**opts)
    j,info,state=load_checkpoint(b)
    assert j==10 and info['adm_transfer'] and 'ale_report' in info
    assert info['projection']['gauge_policy']=='relax_covariant'
    assert info['projection']['material_policy']=='fixed canonical momentum per label v1'
    projections={}
    for f in sorted(b.glob('segment_*/steps.jsonl')):
        for line in f.read_bytes().splitlines():
            row=json.loads(line)
            report=row['diagnostics']
            assert report['sample_lapse2_min']>0 and report['clock_min']>0
            if 'projection' not in report:continue
            v=projections[row['step']]=report['projection']
            assert v['status']=='applied'
            assert v['material_transport']['max_scaled_defect']<1.e-10
            assert v['material_transport']['min_normal_margin']>0.
            assert v['after']['norm']<v['before']['norm']
            assert v['after']['gauge']<v['before']['gauge']
            assert v['max_delta_g']<=.5*v['delta_tau']*v['prior_max_v']+1.e-14
    assert sorted(projections)==[4,8]
    production.evolve(c,p,d,2,restart=(j,info,state),**opts)
    j,second,_=load_checkpoint(d)
    assert j==12 and second['projection']==info['projection']
    assert second['adm_transfer'] and second['rim']['cap']==8
    with ArchiveReader([a,b,d]) as reader:
        assert reader.last==j and np.all(np.diff(reader.knots)>0)
        for i in [2,4,8,10]:
            tau=reader.time_at(i)
            jet=reader.at(tau,[.13,-.05,.2])
            for side in (0.,np.inf):
                np.testing.assert_allclose(reader.at(np.nextafter(tau,side),[.13,-.05,.2]),jet,atol=2.e-11)


def test_rejected_projection_restores_material(monkeypatch):
    import subcycle
    c=Config(sx=12,sy=10,nz=12,amp=.004,dt=.003)
    q=adaptive.build(c,adaptive.Policy(epoch=16),face_batch=4)
    s=Solver(c,mesh=q,cut=True,causal=True,warn_surface=True)
    # The analytic initial K_xx has zero scalar Hamiltonian defect. Give
    # the elliptic solve a resolved spatial perturbation so this test
    # checks actual material transport, independent of roundoff in T.
    u=s.U.get()
    u[4,q.nx//2,q.ny//2,:]=1.e-5
    s.U.set(u)
    local=subcycle.Subcycle(s)
    local.stage(check=True)
    s._check('initial')
    old,mat,source=s.U.get(),s.M.get(),s.T.get()
    original=projection.elliptic.solve
    monkeypatch.setattr(projection.elliptic,'solve',lambda *a:tuple(-v for v in original(*a)))
    report=projection.Projector(q).project(local,np.empty_like(old),s.dt)
    assert report['status']=='no_descent'
    assert report['material_transport']['max_abs_delta_v2']>0.
    np.testing.assert_array_equal(s.M.get(),mat)
    np.testing.assert_array_equal(s.U.get(),old)
    np.testing.assert_array_equal(s.T.get(),source)
    assert local._prepared and s.step==0


def test_canonical_projection_checkpoint(tmp_path):
    """Restart precisely at the joint correction, without applying it twice."""
    c=Config(sx=16,sy=16,nz=12,dt=.0056,amp=.008,radius_m=2.,a_m=.3)
    p=adaptive.Policy(epoch=16)
    src,dst=tmp_path/'joint',tmp_path/'continued'
    opts=dict(check_every=4,checkpoint_every=4,window=4,raw=False,tol=1.e-8,
              warn_surface=True,pipeline=True)
    production.evolve(c,p,src,6,v7=True,**opts)
    _,original,end=load_checkpoint(src)
    saved=load_checkpoint(src/'checkpoint_000000000004.npz')
    assert saved[1]['restart_phase']=='synchronized'
    production.evolve(c,p,dst,2,restart=saved,**opts)
    j,repeated,state=load_checkpoint(dst)
    assert j==6 and repeated['times']==original['times'][4:]
    for name in ('metric','material'):
        np.testing.assert_allclose(state[name],end[name],rtol=1.e-11,atol=2.e-13)
    with ArchiveReader([src,dst]) as reader:
        assert np.max(abs(reader.frame(4)[:10]-saved[2]['metric'][:10]))<=opts['tol']
    small=tmp_path/'small'
    cap=saved[1]['next_dt']*.5
    production.evolve(c,p,small,3,restart=load_checkpoint(src/'checkpoint_000000000004.npz'),
                      max_dt=cap*2*c.a_m/np.pi,gravity_cfl=.06,**opts)
    j,limited,_=load_checkpoint(small)
    assert j==7 and limited['times'][0]==original['times'][4]
    assert np.all(np.diff(limited['times'])<=cap+1.e-15)
    rows=[json.loads(line)['diagnostics'] for f in small.glob('segment_*/steps.jsonl')
          for line in f.read_bytes().splitlines()]
    assert len(rows)==4 and rows[0]['next_dt']<rows[0]['step_dt']
    for r in rows:
        if not r['subcycle_midpoint']:
            assert r['next_dt']*r['gravity_courant']/r['step_dt']<=.06+1.e-14
