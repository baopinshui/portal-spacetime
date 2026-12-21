"""GPU tests on the same coupled path used by production."""
import json
import numpy as np
import pytest
import adaptive,continuum,control,production,slicing,subcycle
from solver import Solver,Config
from adaptive_io import load_checkpoint


def _case(amp=.001,ko=.16,pad=1.):
    c=Config(sx=14,sy=16,nz=12,dt=.004,amp=amp,radius_m=2.,a_m=.3,pad=pad)
    q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True,rim_planes=6,face_batch=4)
    slicing.configure(q,None,(36.,.4))
    q.info['continuous']=continuum.settings(ko=ko)
    return Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)


def test_budget():
    for r,a in ((3.,9.),(5.,0.),(0.,1.e10)):
        h=control.acceleration_interval(r,a,.36)
        assert h*r+.5*h*h*a==pytest.approx(control.frame_interval(1.,.36))
    with pytest.raises(FloatingPointError):control.acceleration_interval(1.,np.nan,.34)
    with pytest.raises(ValueError):continuum.settings(damping=-1.)
    with pytest.raises(ValueError):continuum.settings(ko=.51)


def test_static_unchanged():
    s=_case(0.)
    L=subcycle.Subcycle(s,adaptive_cfl=True)
    for j in range(4):
        L.stage(check=True)
        d={}
        control.prepare(L,d)
        s.mesh.info['times'].append(s.mesh.info['times'][-1]+s.dt)
        L.evolve(prepared=True)
    assert np.max(abs(s.U.get()))<2.e-12
    assert np.max(abs(s.M.get()))<2.e-12
    assert s.force_stats['force_ratio']<1.e-10


def test_control_work_and_acceleration():
    s=_case()
    rng=np.random.default_rng(3222)
    q=s.mesh
    u=s.U.get()
    u[10:]=.001*rng.normal(size=u[10:].shape)
    s.U.set(u)
    m=s.M.get()
    s.stage(check=True,measure_cfl=True)
    s._check('control')
    acc=s.Gacc.get()
    # The control makes no change to the received physical state or kinematics.
    assert np.array_equal(u,s.U.get()) and np.array_equal(m,s.M.get())
    np.testing.assert_allclose(acc[:10,2:-2,2:-2],s.dt*u[10:,2:-2,2:-2],rtol=1.e-13,atol=1.e-15)
    a=s.feedback
    s.Gacc.fill(0.)
    a.dissipate(s)
    w=np.gradient(q.x)[:,None,None]*np.gradient(q.y)[None,:,None]
    assert np.sum(w*u[10:]*s.Gacc.get()[10:])<0.
    assert np.max(abs((s.Gacc.get()[10:]*w).sum(axis=(1,2,3))))<2.e-14
    assert s.force_stats['frame_accel']>0.
    assert s.force_stats['force_power']>0.
    # Independent normal-frame norm at zero shift/lapse=1.
    import geometry
    g=geometry.metric(q.x[:,None],q.y[None,:],q.D)[0].transpose(2,3,0,1)
    g[...,0,0]=1
    L=np.linalg.inv(np.linalg.cholesky(g))[:,:,None]
    b=np.empty((*q.shape,4,4))
    i,j=np.triu_indices(4)
    b[...,i,j]=b[...,j,i]=np.moveaxis(acc[10:]/s.dt,0,-1)
    exact=np.linalg.norm(L@b@L.swapaxes(-1,-2),axis=(-1,-2)).max()
    assert s.force_stats['frame_accel']==pytest.approx(exact,rel=1.e-11)


def test_replay_restart(tmp_path):
    c=Config(sx=16,sy=16,nz=12,dt=.0056,amp=.008,radius_m=2.,a_m=.3)
    p=adaptive.Policy(epoch=8)
    a,b,d=(tmp_path/name for name in ('parent','child','restart'))
    kw=dict(check_every=2,checkpoint_every=4,window=2,raw=False,tol=1.e-8,warn_surface=True,pipeline=True)
    production.evolve(c,p,a,2,rim_planes=0,**kw)
    production.evolve(c,p,b,8,restart=load_checkpoint(a),v8=True,rim_planes=8,**kw)
    j,info,state=load_checkpoint(b)
    assert j==10 and info['continuous']['component_join_step']==2
    assert info['projection']['every']==0
    for path in b.glob('segment_*/steps.jsonl'):
        for line in path.read_bytes().splitlines():
            row=json.loads(line)['diagnostics']
            assert 'projection' not in row
            if not row['subcycle_midpoint']:
                assert row['force_bound']*row['next_dt']<=1.+1.e-12
    production.evolve(c,p,d,3,restart=(j,info,state),**kw)
    k,child,_=load_checkpoint(d)
    assert k==13 and child['continuous']==info['continuous']
    with pytest.raises(ValueError,match='incompatible'):
        production.evolve(c,p,tmp_path/'bad',3,v8=True,project_every=1,**kw)


def test_dissipates_normal_not_coordinate_wave():
    s=_case(0.)
    q=s.mesh
    import geometry
    base=geometry.metric(q.x[:,None],q.y[None,:],q.D)[0]
    # Choose a supercritical constant shift in the core, and a wave
    # comoving with that shift. Every evolved normal derivative vanishes.
    u=s.U.get()
    u[9]=(.01*(-1.)**np.arange(q.ny))[None,:,None]
    beta=2.
    u[2]=beta*base[2,2,:,:,None]
    u[1]=beta*base[1,2,:,:,None]
    u[0]=beta**2*base[2,2,:,:,None]
    u[9]+=.02*np.sin(4*q.y)[None,:,None]
    slopes=np.diff(u[:10],axis=2)/np.diff(q.y)[None,None,:,None]
    iw=1./np.diff(q.y)
    u[10:,:,1:-1]=beta*(slopes[:,:,1:]*iw[None,None,1:,None]+slopes[:,:,:-1]*iw[None,None,:-1,None])/(iw[1:]+iw[:-1])[None,None,:,None]
    assert np.max(abs(u[19]))>.03
    s.U.set(u)
    s.Gacc.fill(0.)
    s.feedback.dissipate(s)
    assert np.max(abs(s.Gacc.get()))<1.e-14


def test_packed_assembly_on_stretched_cells():
    c=Config(sx=16,sy=16,nz=12,dt=.004,amp=0.,a_m=.3,radius_m=2.)
    def model(enabled):
        q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True,rim_planes=8,face_batch=4)
        x,y=[np.r_[a[0]-np.arange(9,0,-1)*.21,a,a[-1]+np.arange(1,10)*.21] for a in (q.x,q.y)]
        q.adapt(x,y)
        slicing.configure(q,None,(36.,1.6))
        if enabled:q.info['continuous']=continuum.settings()
        return Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)
    a,b=model(False),model(True)
    assert b.pack_size>0
    q=a.mesh
    m=a.M.get()
    m[0]=.29*np.tanh(5*q.rx[:,None,None])+.055
    m[1]=.26*np.tanh(3*q.ry[None,:,None])-.069
    u=a.U.get()
    u[:]=np.random.default_rng(15).normal(size=u.shape)*1.e-4
    for s in (a,b):
        s.M.set(m)
        s.U.set(u)
        s.stage(check=True,measure_cfl=True)
        s._check('packed')
    assert a.heads[-4:].get().max()>=2
    np.testing.assert_allclose(a.T.get(),b.T.get(),rtol=1.e-11,atol=2.e-12)
    np.testing.assert_allclose(a.Macc.get(),b.Macc.get(),rtol=1.e-11,atol=2.e-12)
