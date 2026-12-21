"""Cartesian subcycling tests, including the actual stationary GH operator."""
from types import SimpleNamespace
import json
import numpy as np
import pytest
from numpy.testing import assert_allclose
if __package__:
    from . import impact_cartesian_amr as mesh,impact_cartesian_subcycle as sc
else:
    import impact_cartesian_amr as mesh,impact_cartesian_subcycle as sc


class _Flat:
    def anchor(self,chart,x):
        shape=x.shape[:-1]+(4,4)
        G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),shape).copy()
        return G,np.zeros(shape),np.zeros(shape),np.zeros(shape)


def _patch(chart=1,viscosity=0.,halo=2):
    n=9
    parent=np.zeros((n,n,n,4,4))
    f=SimpleNamespace(chart=chart,h=.2,frame=_Flat(),site=SimpleNamespace(origin=np.zeros(3)),
        active=np.ones((n,n,n),bool),V=parent.copy(),balance=True,gauge_rate=0.,
        viscosity=viscosity,damping=.5)
    return mesh.Patch(f,[2]*3,[6]*3,halo=halo),(parent,parent.copy())


def test_fine_diffusion_uses_two_substeps_and_current_cone():
    if __package__:
        from .impact_cartesian import Hierarchy
        from .impact_stationary_viscosity import FaceOperator
    else:
        from impact_cartesian import Hierarchy
        from impact_stationary_viscosity import FaceOperator
    p,_=_patch(viscosity=1.05)
    hierarchy=Hierarchy.__new__(Hierarchy)
    hierarchy.patches=[p]
    u=np.zeros_like(p.reference()[0])
    hierarchy.fine=[(u,u.copy())]
    p.field.lap=sc.sg._lap
    assert hierarchy.diffusion_radius()==pytest.approx(6.*1.05/p.h)
    p.field.lap=FaceOperator(1.05)
    u[3,3,3,0,0]=-3.
    assert hierarchy.diffusion_radius()==pytest.approx(6.*np.hypot(1.05,np.sqrt(3.))/p.h)


def test_increment_sync_preserves_preexisting_fine_detail_and_rate():
    p,left=_patch()
    p.field.V[...,0,1]=.42
    p.reference()[1][...,0,1]=.39
    dt=.012
    right=(left[0]+dt*p.field.V,left[1])
    a,b=sc.prolong(p,left),sc.prolong(p,right)
    assert_allclose(a[1][...,0,1],.03,atol=1.e-15)
    rng=np.random.default_rng(432)
    shift,slope=rng.normal(size=(2,)+a[0].shape)
    start=a[0]+shift,a[1]+slope
    end=b[0]+shift+dt*slope,b[1]+slope
    delta,defect=sc._feedback(p,start,end,a,b,dt)
    assert max(defect)<1.e-14
    for d in delta:assert_allclose(d,0.,atol=5.e-15)


def test_adjustment_value_and_slope_at_both_knots():
    rng=np.random.default_rng(91)
    u,w,y,z,V,d,e=rng.normal(size=(7,4,4))
    dt=.031
    def sample(a):return sc.sample((u,w),(y,z),(d,e),V,dt,a)
    np.testing.assert_array_equal(sample(0.),(u,w))
    np.testing.assert_array_equal(sample(1.),(y+d,z+e))
    for a in (0.,.2,.8,1.):
        k=1.e-4 if a<.5 else -1.e-4
        q,v=sample(a)
        estimate=(-11.*q+18.*sample(a+k)[0]-9.*sample(a+2.*k)[0]+2.*sample(a+3.*k)[0])/(6.*k*dt)
        assert_allclose(estimate,V+v,atol=1.e-8)
        assert_allclose(sample(a),sc.sample((u,w),sample(1.),None,V,dt,a))


def test_fine_vacuum_and_free_wave():
    p,zero=_patch(chart=3,viscosity=.2)
    dt=.0004
    rest=sc.advance(p,zero,zero,dt)
    assert rest.report['substeps']==2 and rest.report['cfl']>0.
    for d in rest.delta+rest.fine:assert not np.any(d)
    initial=tuple(d.copy() for d in rest.fine)
    i=tuple(np.array(p.shape)//2)
    initial[0][i+(1,1)]=1.e-4
    wave=sc.advance(p,zero,zero,dt,state=initial)
    assert sc._peak(wave.fine[1])>0.
    assert sc._peak(wave.delta[1])>0.
    assert initial[0][i+(1,1)]==1.e-4
    assert not initial[1].any()
    assert all(not a[p.halo].any() for a in wave.fine)
    json.dumps(wave.report,allow_nan=False)


def test_time_resolved_material_and_boundary_impulse():
    p,zero=_patch()
    dt=1.e-5
    start=.75
    T=np.zeros(p.shape+(4,4))
    T[...,1,2]=T[...,2,1]=.001
    saved=T.copy()
    times=[]
    def source(t):
        times.append(t)
        return T
    step=sc.advance(p,zero,zero,dt,t0=start,source=source)
    assert_allclose(times,start+dt*np.array([0.,.25,.375,.5,.75,.875]),atol=1.e-15,rtol=0.)
    i=tuple(np.array(p.shape)//2)+(1,2)
    assert step.fine[0][i]==pytest.approx(.001*dt**2,rel=1.e-6,abs=1.e-20)
    assert step.fine[1][i]==pytest.approx(.002*dt,rel=1.e-6,abs=1.e-18)
    early=sc.advance(p,zero,zero,dt,events=[(0.,T)])
    late=sc.advance(p,zero,zero,dt,events=[(dt,T)])
    assert early.fine[0][i]==pytest.approx(.002*dt,rel=1.e-5)
    assert late.fine[0][i]==0.
    assert late.fine[1][i]==pytest.approx(.002,rel=1.e-13)
    assert late.report['event_peak']==.001
    np.testing.assert_array_equal(T,saved)
    assert all(not d.any() for d in zero)


def test_fine_viscosity_needs_both_halo_rows():
    p,zero=_patch(halo=1,viscosity=.2)
    with pytest.raises(ValueError,match='halo'):
        sc.advance(p,zero,zero,.01)
