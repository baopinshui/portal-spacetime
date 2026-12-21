"""CPU checks for nested interior refinement and exact restart joins."""
import numpy as np
import pytest

if __package__:
    from . import adaptive,geometry,rim_select
    from .test_free_face_grid import setup_grid,inherited_equal
    from .test_rim_select import fixture,check_nested
else:
    import adaptive,geometry,rim_select
    from test_free_face_grid import setup_grid,inherited_equal
    from test_rim_select import fixture,check_nested


def grid():
    q,a,info,m=fixture(64,64,4)
    q.D=2*np.pi/.6
    q.dz=2*np.pi*q.D/q.body[-1]
    return q,a,info,m


def evolve(q,a,info,m,*,shear=0.,cap=60,batch=8):
    f=np.zeros((20,*map(len,a),q.body[-1]))
    if shear:
        # Fixed determinant. The off-diagonal shear of the spatial
        # metric varies around a single azimuth and is invisible to J.
        x,y=a
        g=geometry.metric(x[:,None],y[None,:],q.D)[0]
        r=shear*np.exp(-8*(x[:,None]**2+y[None,:]**2))
        r[(abs(x[:,None])>q.rx[-1]) | (abs(y[None,:])>q.ry[-1])]=0.
        f[5,:,:,2]=r*np.sqrt(g[1,1]*g[2,2])
        f[7,:,:,2]=r**2*g[2,2]
    b,r=rim_select.select(q,a,info,f,m,cap,face_batch=batch,volume_jump=.2,v8=True)
    check_nested(q,a,b,r)
    assert sum(r['added'])<=batch
    assert r['total']==[p+d for p,d in zip(r['previous'],r['added'])]
    assert r['core_total'] is not info.get('rim',{}).get('core_total')
    return b,dict(info,axes_xy=b,rim=r)


def test_quiet_and_volume_preserving_shear():
    q,a,info,m=grid()
    _,quiet=evolve(q,a,info,m)
    assert quiet['rim']['reason']=='below threshold'
    b,new=evolve(q,a,info,m,shear=.95)
    r=new['rim']
    assert r['witness']['jump']<1.e-12
    assert r['core_peak']['kind']=='second' and r['core_peak']['z']==2
    assert min(r['core_total'])>0
    assert sum(r['core_total'])==sum(r['added'])
    for x,y,h in zip(a,b,(q.dx,q.dy)):
        assert np.allclose(np.diff(np.setdiff1d(y,x)),h)


def test_free_faces_cannot_exhaust_interior_or_crowd_one_axis():
    q,a,info,m=grid()
    start=a
    # Drive both moving banks through many marked bins, in one phase.
    m[0,0]=q.dx*6*np.sin(5*q.ry[:,None])
    m[1,1]=q.dy*6*np.sin(4*q.rx[:,None,None])
    for _ in range(6):
        a,info=evolve(q,a,info,m)
    assert sum(info['rim']['total'])==30
    assert info['rim']['core_total']==[0,0]
    for _ in range(5):
        a,info=evolve(q,a,info,m,shear=1.6)
    assert sum(info['rim']['total'])==60
    assert sum(info['rim']['core_total'])==30
    assert min(info['rim']['core_total'])>=8
    # A mirrored, uninterrupted halo covers the two-cell derivative
    # stencil in both axes, also at the former full_15 hotspot.
    for x,y,h,radius in zip(start,a,(q.dx,q.dy),(4,9)):
        added=np.setdiff1d(y,x)
        for s in range(-radius,radius):
            assert np.any(abs(added/h-s-.5)<1.e-10)


def test_earlier_policy_does_not_borrow_from_core():
    q,a,info,m=grid()
    m[0,0]=q.dx*6*np.sin(5*q.ry[:,None])
    m[1,1]=q.dy*6*np.sin(4*q.rx[:,None,None])
    b,r=rim_select.select(q,a,info,None,m,36,face_batch=36,volume_jump=.2)
    assert sum(r['total'])==36
    info.update(rim=r,axes_xy=b)
    for _ in range(4):
        b,info=evolve(q,b,info,m,shear=1.6)
    assert sum(info['rim']['core_total'])==24
    assert sum(info['rim']['total'])==60


def test_last_mirrored_pair_extends_stencil_when_peak_moves():
    q,a,info,m=grid()
    for _ in range(2):
        a,info=evolve(q,a,info,m,shear=1.6,cap=20,batch=4)
    assert sum(info['rim']['core_total'])==8
    x,y=a
    f=np.zeros((20,len(x),len(y),q.body[-1]))
    f[4,:,np.argmin(abs(y-18*q.dy)),1]=.25  # below the independent outer-volume trigger
    b,r=rim_select.select(q,a,info,f,m,20,face_batch=4,volume_jump=.2,v8=True)
    check_nested(q,a,b,r)
    assert r['core_peak']['axis']==1 and sum(r['core_total'])==10
    np.testing.assert_allclose(np.setdiff1d(b[1],y)/q.dy,[-2.5,2.5])


def test_outer_volume_witness_charges_only_outer_budget():
    q,a,info,m=grid()
    f=np.zeros((20,*map(len,a),q.body[-1]))
    f[4,np.argmin(abs(a[0]-q.rx[-1])),len(a[1])//2,1]=-.75
    b,r=rim_select.select(q,a,info,f,m,12,face_batch=8,volume_jump=.2,v8=True)
    check_nested(q,a,b,r)
    assert r['outer_trigger']=='log-volume'
    assert r['core_total']==[0,0] and sum(r['added'])==6


@pytest.mark.parametrize('j',[7,16])
def test_restart_preserves_all_planes_and_clock_then_refines(j):
    c,p,q,f,m=setup_grid()
    q.info['times']=[c.dt*i for i in range(j+1)]
    f[4,q.ox+8,q.oy+8,7]=.4
    r=adaptive.build(c,p,j,q.info,f,material=m,v8=True)
    assert r.info['rim']['reason']=='restart join'
    assert r.info['rim']['added']==[0,0] and r.info['splits']==[0,0]
    assert r.info['times']==[j*c.dt] and r.dt==q.dt
    assert r.info['axes_xy']==q.info['axes_xy']
    assert adaptive.remap(dict(metric=f),q.info,r)['metric'] is f
    end=16 if j==7 else j+2
    assert r.info['epoch_stop']==end
    r.info['times']=[c.dt*i for i in range(j,end+1)]
    s=adaptive.build(c,p,end,r.info,f,material=m,v8=True)
    assert min(s.info['rim']['core_total'])>0
    assert s.info['epoch_stop']==p.horizon(end)
    assert s.info['times']==[end*c.dt]
    g=adaptive.remap(dict(metric=f),r.info,s)['metric']
    inherited_equal(r,f,s,g)


def test_invalid_spatial_metric_is_not_refined_away():
    q,a,info,m=grid()
    f=np.zeros((20,*map(len,a),q.body[-1]))
    f[4,len(a[0])//2,len(a[1])//2,-1]=-1.01
    with pytest.raises(FloatingPointError):
        rim_select.select(q,a,info,f,m,60,face_batch=8,volume_jump=.2,v8=True)
