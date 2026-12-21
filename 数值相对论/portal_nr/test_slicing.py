"""Dynamic gauge, normal-frame material data and restart invariants."""
import numpy as np
import pytest
import adm, ale, adaptive, slicing, production, subcycle
from adaptive_io import load_checkpoint, ArchiveReader
from solver import Config, Solver


def test_ramp_and_window():
    c=Config(sx=12,sy=12,nz=12)
    q=adaptive.build(c,adaptive.Policy(epoch=8),face_batch=4)
    slicing.configure(q,None,(36.,.023))
    f=q.info
    assert slicing.strengths(f,0.)==(0.,0.)
    assert slicing.strengths(f,.023)==(36.,0.)
    t=.009
    h=1.e-7
    d=(slicing.strengths(f,t+h)[0]-slicing.strengths(f,t-h)[0])/(2*h)
    assert d==pytest.approx(slicing.strengths(f,t)[1],rel=1.e-9)
    x,y=np.mgrid[-2.6:2.6:89j,-2.6:2.6:87j]
    w,wx,wy=slicing.profile(x,y)
    for i,v in enumerate((wx,wy)):
        delta=np.eye(2)[i]*h
        r=slicing.profile(x+delta[0],y+delta[1])[0]
        l=slicing.profile(x-delta[0],y-delta[1])[0]
        np.testing.assert_allclose((r-l)/(2*h),v,atol=4.e-8)
    outside=np.maximum(abs(x),abs(y))>=2.5
    assert np.all(w[np.maximum(abs(x),abs(y))<=1.8]==1.)
    assert not np.any((abs(w)+abs(wx)+abs(wy))[outside])
    with pytest.raises(ValueError,match='cannot change'):
        slicing.configure(q,f,(72.,.023))
    with pytest.raises(ValueError,match='synchronized'):
        slicing.configure(q,dict(f,restart_phase='dense midpoint'),None)


def test_velocity_remap():
    rng=np.random.default_rng(258)
    # Arbitrary local triads, including a large shift and a small lapse.
    base=np.zeros((10,13))
    base[[0,4,7,9]]=np.array([-1,1,1,1])[:,None]
    delta=rng.normal(0,.25,base.shape)
    delta[0,0]=-9.
    delta[1:4,0]=[10.,11.,-5.]
    alpha,beta,L=adm.normal_frame(delta,base)
    w=rng.normal(0.,.6,beta.shape)
    v=ale._velocity(w,alpha,beta,L)
    np.testing.assert_allclose(ale._proper(v,alpha,beta,L),w,atol=2.e-10,rtol=1.e-10)
    # Cubic coordinate interpolation can leave the cone even in flat space.
    old=np.arange(4,dtype=float)
    new=np.array([0.,1.5,2.,3.])
    v=np.zeros((3,4))
    v[0]=[-.97,.97,.97,-.97]
    assert ale._interpolate_axis(v,1,old,new)[0,1]>1.
    alpha,beta,L=adm.normal_frame(np.zeros((10,4)),base[:,:4])
    w=ale._proper(v,alpha,beta,L)
    out=ale._velocity(ale._interpolate_axis(w,1,old,new),alpha,beta,L)
    assert np.max(np.linalg.norm(out,axis=0))<1.
    v[0,0]=1.
    with pytest.raises(ValueError,match='non-timelike'):ale._proper(v,alpha,beta,L)


def test_rezone_conserves_charges():
    c=Config(sx=20,sy=18,nz=12,amp=0.,dt=.01)
    q=adaptive.build(c,adaptive.Policy(epoch=16),face_batch=4)
    m=np.zeros((6,2,*q.body))
    g=np.zeros((20,*q.shape))
    x,y,z=np.ix_(q.rx,q.ry,q.z/q.D)
    m[0]=-.3*np.sin(2*x)*(1-.05*np.sin(z))
    m[1]=.012*np.sin(y)*np.cos(z)
    m[3]=.15*np.cos(3*x)
    m[4]=.05*np.sin(z)
    m[5]=.10*np.cos(z)
    m[3:,1]*=-.91
    gx,gy=np.ix_(q.x,q.y)
    g[1]=(.06*np.cos(gx+gy))[...,None]
    g[0]=(.02*np.cos(gx-gy))[...,None]
    saved=m.copy()
    state,report=ale.rezone_state(q,dict(metric=g,material=m))
    assert report['accepted'],report
    np.testing.assert_array_equal(m,saved)
    assert report['new']['min_clock_sq']>0
    assert max(r['after'] for r in report['projection'])<3.e-13
    assert not np.shares_memory(state['material'],m)


def test_vacuum_metric_interpolation():
    import adaptive_io,geometry
    x=np.linspace(1.75,3.,6)
    y=np.linspace(-1.,1.,7)
    mid=(x[2]+x[3])/2
    new=np.insert(x,3,mid)
    f=np.zeros((20,len(x),len(y),8))
    f[1,2]=1.6
    f[1,3]=-1.6
    f[0,2:4]=1.6**2
    f[11]=.1
    f[10]=.2*f[1]
    assert adaptive_io._insert(f,x,new,1)[0,3].min()>1.
    g=adaptive_io._insert(f,x,new,1,adm_geometry=(y,10.))
    np.testing.assert_array_equal(g[:,np.searchsorted(new,x)],f)
    base=geometry.metric(mid,y,10.)[0][np.triu_indices(4)]
    u=adm.encode(g[:,3],base[...,None])
    np.testing.assert_allclose(u[[0,1,10]],0.,atol=1.e-14)
    np.testing.assert_allclose(u[11],.1,atol=1.e-14)


def test_restart_with_active_gauge(tmp_path):
    c=Config(sx=16,sy=16,nz=12,dt=.004,amp=.008,radius_m=2.,a_m=.3)
    p=adaptive.Policy(epoch=8)
    src,dst=tmp_path/'driver',tmp_path/'resume'
    opts=dict(check_every=4,checkpoint_every=4,window=4,raw=False,tol=1.e-8,
              warn_surface=True,pipeline=True,project_every=4)
    production.evolve(c,p,src,10,v7=True,lapse_driver=(12.,.04),**opts)
    _,original,end=load_checkpoint(src)
    saved=load_checkpoint(src/'checkpoint_000000000004.npz')
    assert 0.<slicing.strengths(saved[1])[0]<12.
    production.evolve(c,p,dst,6,restart=saved,**opts)
    j,meta,state=load_checkpoint(dst)
    assert meta['slicing']==original['slicing'] and j==10
    assert meta['times']==original['times'] and meta['clock']==original['clock']
    for name in ('metric','material'):
        np.testing.assert_allclose(state[name],end[name],rtol=1.e-11,atol=5.e-13)
    with ArchiveReader([src,dst]) as reader:
        assert np.all(np.diff(reader.knots)>0)
        assert np.isfinite(reader.at(reader.time_at(4),[.1,.1,.3])).all()


def test_subcycle_ramp_times():
    from test_subcycle import _mesh,distance
    h=.004
    q=_mesh(h)
    q.info['times']=[0.,h,2*h]
    slicing.configure(q,None,(15.,.018))
    s=Solver(q.c,mesh=q,causal=True,cut=True,warn_surface=True)
    f=s.U.get()
    f[0]=.02
    s.U.set(f)
    ref=Solver(q.c,s.snapshot(),mesh=q,causal=True,cut=True,warn_surface=True)
    local=subcycle.Subcycle(s)
    core=distance(q)<=0
    for i in range(2):
        local.evolve()
        ref.evolve()
        assert local.pending==(i==0)
        np.testing.assert_allclose(s.U.get()[:,core],ref.U.get()[:,core],atol=2.e-13,rtol=0.)
