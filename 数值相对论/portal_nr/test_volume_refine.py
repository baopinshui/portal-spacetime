"""Volume-triggered refinement and synchronized archive joins."""
import numpy as np
import pytest
import adaptive,adaptive_io,production
from test_free_face_grid import setup_grid,inherited_equal


def test_detect_compression_and_preserve_knots():
    c,p,q,f,m=setup_grid()
    q.info.update(adm_transfer=True)
    q.info['rim'].update(face_batch=8)
    # Unchanged reference geometry is not a trigger, even on the chart seam.
    def make(**opts):
        return adaptive.build(c,p,7,q.info,f,material=m,face_batch=10,rim_planes=10,**opts)
    quiet=make(volume_jump=.45)
    assert quiet.info['rim']['witness']['jump']<1.e-13
    assert quiet.info['rim']['added']==[0,0]
    x=q.ox+6
    y=q.oy+1
    f[4,x,y,6]=-.75
    assert make().info['rim']['added']==[0,0]
    r=make(volume_jump=.45)
    a=r.info['rim']
    assert a['selection']=='log-volume jump' and sum(a['added'])==10
    assert a['witness']['jump']==pytest.approx(np.log(2.))
    assert a['witness']['z']==6
    for axis in (r.x,r.y):
        np.testing.assert_allclose(axis,-axis[::-1],atol=1.e-12)
    g=adaptive.remap(dict(metric=f),q.info,r)['metric']
    inherited_equal(q,f,r,g)
    again=adaptive.build(c,p,7,r.info,g,material=m,rim_planes=18)
    assert again.info['rim']['volume_jump']==.45
    assert again.info['rim']['added']==[0,0]
    bad=dict(q.info,restart_phase='dense midpoint')
    with pytest.raises(ValueError,match='synchronized'):
        adaptive.build(c,p,7,bad,f,material=m,volume_jump=.3)
    with pytest.raises(ValueError,match='volume'):
        make(volume_jump=0.)
    f[4,x,y,6]=-1.1
    with pytest.raises(FloatingPointError):make(volume_jump=.45)


def test_volume_restart_archive(tmp_path):
    from test_rim_momentum import _data
    c,p,q,state=_data(step=1)
    src,dst=tmp_path/'unrefined',tmp_path/'refined'
    opts=dict(raw=False,window=1,checkpoint_every=1,project_every=0,
              warn_surface=True,reserve=0,v7=True)
    production.evolve(c,p,src,1,restart=(1,q.info,state),lapse_driver=(4.,.01),**opts)
    restart=adaptive_io.load_checkpoint(src)
    production.evolve(c,p,dst,1,restart=restart,volume_jump=.00001,face_batch=4,**opts)
    with adaptive_io.ArchiveReader([src,dst]) as reader:
        a=reader.info_at(2)['rim']
        assert a['selection']=='log-volume jump'
        assert sum(a['added'])==4
        assert reader.last==3 and np.all(np.diff(reader.knots)>0.)
        assert a['correction']['momentum']['corrected']['max_scaled_defect']<1.e-10

