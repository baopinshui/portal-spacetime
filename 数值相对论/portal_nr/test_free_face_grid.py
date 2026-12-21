"""CPU-only free-face selection, ADM prolongation and cross-version recovery."""
import numpy as np
import pytest
if __package__:
    from . import adaptive,adaptive_io,rim_prolong,geometry
    from .solver import Config
else:
    import adaptive,adaptive_io,rim_prolong,geometry
    from solver import Config


def setup_grid():
    c=Config(sx=16,sy=16,nz=12,dt=.004)
    p=adaptive.Policy(epoch=16)
    q=adaptive.build(c,p,rim_planes=0)
    q.info.update(times=[c.dt*i for i in range(8)],restart_phase='synchronized')
    return c,p,q,np.zeros((20,*q.shape)),np.zeros((6,2,*q.body))


def inherited_equal(q,f,r,g):
    x,y=np.searchsorted(r.x,q.x),np.searchsorted(r.y,q.y)
    assert g[:,x[:,None],y].tobytes()==f.tobytes()


def test_synchronized_activation_and_batch():
    c,p,q,f,m=setup_grid()
    q.info['ale_axes']=[(x+.06*np.sin(2*x)).tolist() for x in (q.rx,q.ry)]
    quiet=adaptive.build(c,p,7,q.info,f,material=m,face_batch=4)
    assert quiet.info['rim']['reason']=='below threshold'
    m[0,1,9,0,4]=-.8*q.dx
    with pytest.raises(ValueError,match='synchronized'):
        adaptive.build(c,p,7,dict(q.info,restart_phase='dense midpoint'),f,
                       material=m,face_batch=4)
    r=adaptive.build(c,p,7,q.info,f,material=m,face_batch=4,rim_planes=8)
    assert r.info['rim']['added']==[2,2]
    assert r.rim_proposal==q.dt and r.dt==q.dt*.5
    assert r.info['times']==[q.info['times'][-1]]
    g=adaptive.remap(dict(metric=f),q.info,r)['metric']
    assert not np.any(g)
    resumed=adaptive.build(c,p,7,r.info,g,material=m)
    assert resumed.info['rim']['face_batch']==4
    assert resumed.info['rim']['added']==[0,0]
    assert adaptive.remap(dict(metric=g),r.info,resumed)['metric'] is g
    r.info['times']=[r.info['times'][0]+i*r.dt for i in range(10)]
    s=adaptive.build(c,p,16,r.info,g,material=m)
    assert s.info['rim']['previous']==[2,2]
    assert sum(s.info['rim']['total'])==8
    for a,b in zip((r.x,r.y),(s.x,s.y)):
        np.testing.assert_array_equal(b[np.searchsorted(b,a)],a)


def test_opposed_shifts_at_face():
    c,p,q,f,m=setup_grid()
    i,j,k=q.ox+10,q.oy,4
    f[1,i:i+2,j,k]=[1.5,-1.5]
    f[0,i:i+2,j,k]=2.25
    f[11,i:i+2,j,k]=.3
    f[10,i:i+2,j,k]=.6*f[1,i:i+2,j,k]
    # A stronger contraction elsewhere should not hide this signature loss.
    m[0,1,9,0,2]=-.91*q.dx
    r=adaptive.build(c,p,7,q.info,f,material=m,face_batch=4)
    x=.5*(q.x[i]+q.x[i+1])
    a,b=np.searchsorted(r.x,x),np.searchsorted(r.y,q.y[j])
    assert r.x[a]==x and r.info['rim']['axes'][0]['peak_lapse_loss']>1.
    raw=adaptive_io._insert(f,q.x,r.x,1)
    assert raw[0,a,j,k]>1. and abs(raw[1,a,j,k])<1.e-14
    g=adaptive.remap(dict(metric=f),q.info,r)['metric']
    inherited_equal(q,f,r,g)
    np.testing.assert_allclose(g[:10,a,b,k],0.,atol=1.e-14)
    assert g[11,a,b,k]==pytest.approx(.3*9/8)
    assert g[10,a,b,k]==pytest.approx(0.,abs=1.e-14)


def test_retraction_differential_and_large_update():
    ref=geometry.metric(.2,.4,30.)[0][np.triu_indices(4)][:,None]
    rng=np.random.default_rng(3)
    u=.04*rng.standard_normal((20,7))
    v=1.e-6*rng.standard_normal(u.shape)
    change=.5*(rim_prolong._retract(u,v,ref)-rim_prolong._retract(u,-v,ref))
    np.testing.assert_allclose(change,v,atol=2.e-15,rtol=0.)
    v[4]=-2.
    w=rim_prolong._retract(u,v,ref)
    assert np.all(w[4]+ref[4]>0.) and np.all(u[4]+v[4]+ref[4]<0.)


def test_cross_version_restart(tmp_path):
    c,p,q,f,m=setup_grid()
    m[0,1,9,0,4]=-.6*q.dx
    f[0,q.ox+8,q.oy,4]=.003
    f[14]=.001
    r=adaptive.build(c,p,7,q.info,f,material=m,face_batch=4)
    g=adaptive.remap(dict(metric=f),q.info,r)['metric']
    corr=rim_prolong.correct(g,np.zeros_like(g[:10]),r.info,q.info['axes_xy'])
    r.info['rim']['correction']=corr
    assert corr['method']=='adm-slice-normal-symbol' and min(corr['peak_increment'])>0.
    inherited_equal(q,f,r,g)

    def record(name,info,step,frame):
        path=tmp_path/name
        with adaptive_io.AdaptiveArchive(path,step,1,raw=True,window=1) as ar:
            with ar.segment(info,step,1) as seg:
                for k in (step,step+1):
                    if k>step:seg.info['times'].append(seg.info['times'][-1]+info['spacing'][0])
                    seg.push(k,frame,lambda:dict(metric=frame,material=m),{})
        return path
    q.info['clock'].update(step=6,tau=6*c.dt)
    q.info['times']=[6*c.dt]
    old=record('old',q.info,6,f)
    new=record('new',r.info,7,g)
    with adaptive_io.ArchiveReader([old,new]) as rd:
        np.testing.assert_array_equal(rd.frame(7),g)
        assert rd.last==8
    for i,msg in ((corr['indices'][0][0],'rim correction'),(2,'metric mismatch')):
        altered=g.copy()
        altered[1,i,0,0]+=1.e-6
        bad=record(str(i),r.info,7,altered)
        with pytest.raises(ValueError,match=msg):
            adaptive_io.ArchiveReader([old,bad])
