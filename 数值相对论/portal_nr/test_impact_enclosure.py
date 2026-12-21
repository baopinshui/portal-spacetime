"""Interval preflight checks against the analytic cold chart, no evolution."""
import math
import numpy as np
import pytest
if __package__:
    from . import impact_enclosure as en, impact_expand as ex, impact_geometry as geom
else:
    import impact_enclosure as en, impact_expand as ex, impact_geometry as geom


@pytest.mark.parametrize('umin,pmax',[(.015,.299),(.036,.21),(.095,.15),(.27,.08),(.2999,.002)])
def test_bounds_against_four_metric_and_coframe(umin,pmax):
    pair=ex.solver.Pair()
    # Hold an inward lab time fixed and vary both meridional directions.
    u=np.linspace(umin,pair.a,36)[:,None]
    p=np.linspace(0.,1.,49)*np.minimum(pmax,np.sqrt((pair.a-u)*(pair.a+u)))
    p=p*(1.-1.e-9)
    u=np.broadcast_to(u,p.shape)
    xyz=np.stack((pair.R+pair.b/2+p,0.*p,(pair.a-u)/pair.gamma),axis=-1)
    g,_,_=geom.cold(pair,0.,xyz,1)
    _,E,inside=geom.frame(pair,0.,xyz,1)
    assert inside.all()
    # du=-Gamma dZ on lab time slices, dp=dX at these positions.
    meridian=E[...,:2,[3,1]]*np.array([-1./pair.gamma,1.])
    inv=np.linalg.inv(meridian)
    gradients=inv@inv.swapaxes(-1,-2)
    K,cross,norm=en._partition(pair.a,umin,pmax,du_norm=pair.gamma*math.hypot(1.,pair.v))
    assert np.max(gradients[...,0,0])<=K*K+1.e-12
    assert np.max(abs(gradients[...,0,1]))<=cross+1.e-12
    assert np.max(abs(np.linalg.eigvalsh(g-geom.ETA)))<=norm+1.e-12
    speed=en._speeds(pair,umin,pmax)
    if speed is not None:
        assert np.min(-np.linalg.inv(g)[...,0,0])>=speed['minus_gTT_lower']-1.e-12


def test_no_spurious_hole_in_time_planning():
    # This is only a 2-D preflight. The artificial byte budget isolates
    # geometry from host memory and is never used to allocate a volume.
    pair=ex.solver.Pair()
    mesh=ex.solver.Mesh(pitch=.003,layers=10,positive=10,negative=5,depth=.0003,dx=.005)
    times=[.02347,.02348,.024,.025,.026,.027,.028,.029,.030,.031,.034,.035,.04,.045,.048]
    for t in times:
        info=ex.estimate(pair,mesh,t,t_start=-.00015,max_bytes=10**20)
        assert info['solver_limit']>=t
        assert en._overlap_bound(pair,t,pair.a)<1.
    with pytest.raises(ValueError,match='spacelike|inward'):
        ex.estimate(pair,mesh,.05,t_start=-.00015,max_bytes=10**20)


def test_real_loss_of_spacelikeness_is_not_hidden():
    pair=ex.solver.Pair()
    p=.1035112244
    def inv_clock(u):
        point=np.array([pair.R+pair.b/2+p,0.,(pair.a-u)/pair.gamma])
        return np.linalg.inv(geom.cold(pair,0.,point,1)[0])[0,0]
    assert inv_clock(.0326)>0. and inv_clock(.0328)<0.
    assert en._speeds(pair,.0326,.29) is None
    assert en._speeds(pair,.036,.29) is not None


def test_slabs_only_tighten_if_self_consistent():
    pair=ex.solver.Pair()
    umin=.036
    t=.045
    full=en._speeds(pair,umin,.29)
    front=en._front_speeds(pair,umin,.29,t,full)
    assert front['axial']<=full['axial']
    u=pair.a-pair.gamma*(pair.v+front['axial'])*t
    assert u>umin
    inside=en._speeds(pair,u,.29)
    for axis in ('axial','transverse','depth'):
        assert inside[axis]<=front[axis]+1.e-12
