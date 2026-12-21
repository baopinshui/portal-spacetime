"""V9 forecasting, connected patch geometry and inherited labels."""
import numpy as np
import pytest
if __package__:
    from . import adaptive,geometry,rim_select,rim_predict
    from .test_v8_rim import grid,check_nested,setup_grid
else:
    import adaptive,geometry,rim_select,rim_predict
    from test_v8_rim import grid,check_nested,setup_grid


def _run(q,a,info,f,m,lead=.7,cap=48,batch=16):
    b,r=rim_select.select(q,a,info,f,m,cap,face_batch=batch,volume_jump=.2,
                          v8=True,forecast=lead)
    check_nested(q,a,b,r)
    assert r['total']==[u+v for u,v in zip(r['previous'],r['added'])]
    assert sum(r['added'])<=batch
    return b,dict(info,axes_xy=b,rim=r)


def _frame(q,a):
    return np.zeros((20,*map(len,a),q.body[-1]))


def test_static_translation_and_free_face():
    q,a,old,m=grid()
    f=_frame(q,a)
    m[1,0]=q.dy*2.
    _,new=_run(q,a,old,f,m)
    assert new['rim']['added']==[0,0]
    m[1,0,-2,-1,1]-=.35*q.dy
    _,new=_run(q,a,old,f,m)
    r=new['rim']
    assert r['axes'][1]['stretch']==pytest.approx(.65)
    assert r['added'][0]==0 and r['added'][1]>0
    assert r['core_total']==[0,0]
    assert min(abs(np.array(r['inserted'][1])-r['axes'][1]['position']))<q.dy


@pytest.mark.parametrize('direction',[0,1])
def test_directional_growth_and_stencil_coverage(direction):
    q,a,old,m=grid()
    def field(axes):
        f=_frame(q,axes)
        s=np.exp(-70.*axes[direction]**2)
        np.moveaxis(f[14],direction,0)[:,:,1]=.25*s[:,None]
        return f
    f=field(a)
    initial=f.copy()
    b,new=_run(q,a,old,f,m)
    np.testing.assert_array_equal(f,initial)
    r=new['rim']
    assert r['core_peak']['current']==0. and r['core_peak']['forecast']>.2
    assert r['added'][direction]==16 and r['added'][1-direction]==0
    assert r['core_total']==r['added']
    np.testing.assert_allclose(np.diff(r['inserted'][direction]),q.dx)
    _,covered=_run(q,b,new,field(b),m)
    assert covered['rim']['added']==[0,0] and covered['rim']['reason']=='covered'


def test_matching_and_motion_of_projected_cell():
    q,a,old,m=grid()
    labels=(q.rx,q.ry)
    peak=dict(center=[0.,0.],z=2)
    # A second phase stretched over the witness, then translated clear.
    m[0,1]=2*q.rx[:,None,None]
    np.testing.assert_allclose(rim_predict._footprint(q,labels,m,peak),[3.,1.])
    m[1,1]=2.5
    np.testing.assert_allclose(rim_predict._footprint(q,labels,m,peak),[1.,1.])
    # A nonuniform ALE grid is sampled by its true local label widths.
    m.fill(0.)
    labels=(q.rx+.2*np.sin(2*q.rx),q.ry)
    width=rim_predict._footprint(q,labels,m,peak)
    assert width[0]==pytest.approx(1.+.2*np.sin(2*q.dx)/q.dx)


def test_spacing_prediction():
    q,a,old,m=grid()
    f=_frame(q,a)
    peak=dict(center=[0.,0.],z=2)
    g=geometry.metric(0.,0.,q.D)[0].reshape(4,4)
    i,j=(len(x)//2 for x in a)
    f[14,i,j,2]=-g[1,1]
    f[17,i,j,2]=g[2,2]
    initial,pred=rim_predict._lengths(q,a,f,peak,.5)
    np.testing.assert_allclose(pred/initial,[.8,1.25])


def test_join_then_forecast_uses_epoch_and_actual_clock():
    c,p,q,f,m=setup_grid()
    j=7
    q.info['times']=[c.dt*i for i in range(j+1)]
    q.info['next_dt']=.7*c.dt
    f[4,q.ox+8,q.oy+8,7]=.4
    first=adaptive.build(c,p,j,q.info,f,material=m,v9=True)
    assert first.info['rim']['added']==[0,0] and first.info['rim']['reason']=='restart join'
    end=first.info['epoch_stop']
    first.info['times']=[j*c.dt+(i-j)*first.dt for i in range(j,end+1)]
    next_grid=adaptive.build(c,p,end,first.info,f,material=m,v9=True)
    assert next_grid.info['rim']['forecast_tau']==pytest.approx(first.dt*p.epoch)
    assert sum(next_grid.info['rim']['added'])>0
