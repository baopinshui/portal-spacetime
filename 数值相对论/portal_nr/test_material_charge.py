"""Separate material Noether integrals, CPU action and on-device monitor."""
import numpy as np
import pytest
import adaptive,ale,continuum,material_charge,slicing
from solver import Solver,Config


def build(amp):
    c=Config(sx=16,sy=16,nz=13,dt=.005,a_m=.3,amp=amp,radius=1.17,cx=.18,cy=-.09)
    q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True,rim_planes=6,face_batch=4,v9=True,v8=True)
    q.info['continuous']=continuum.settings(v9=True)
    slicing.configure(q,None,(2.,1.6))
    return Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)


@pytest.mark.parametrize('amp',[0.,.008])
def test_initial_charge(amp):
    s=build(amp)
    s.stage(check=True,measure_cfl=True)
    before=s.snapshot()
    r=material_charge.observe(s)
    for label in r.values():
        assert label['drift']==pytest.approx(0.,abs=2e-15)
        assert label['l1']==pytest.approx(label['initial_l1'],abs=2e-15)
        if not amp:assert label['drift_over_initial_l1'] is None
    for k,a in s.snapshot().items():np.testing.assert_array_equal(before[k],a)


def test_shift_charge_and_stencil():
    s=build(.008)
    q=s.mesh
    rng=np.random.default_rng(1849)
    m=s.M.get()
    m+=.0001*rng.normal(size=m.shape)
    u=s.U.get()
    u[:10]+=.0005*rng.normal(size=u[:10].shape)
    s.M.set(m)
    s.U.set(u)
    s.stage(check=True,measure_cfl=True)
    data=material_charge.observe(s)
    for ph,label in enumerate(('plus','minus')):
        cache,_=ale._phase(q,u,m,ale.labels(q),ale.coefficients(q),ph,
                           (np.zeros(q.mx-1),np.zeros(q.my-1)))
        v=m[3:,ph].reshape(3,-1)
        # Batch-independent CPU derivative dL/dV via the ALE moment routine.
        # A one-row cache returns exactly that point's three components.
        p=np.asarray([ale._charges(v[:,i:i+1],cache[i:i+1],np.zeros(4))[0][:3]
                      for i in range(q.mn)]).T.reshape(3,*q.body)*(1-2*ph)*q.dx*q.dy*q.dz
        y=m[:3,ph]
        def edge(n):return np.roll(y,-n,-1)-np.roll(y,n,-1)
        a=p[2]+np.sum(p*(8*edge(1)-edge(2)),axis=0)/(12*q.dz)
        b=p[2]+np.sum(p*edge(1),axis=0)/(2*q.dz)
        d=data[label]
        np.testing.assert_allclose([d['value'],d['second'],d['l1'],d['spatial_pz']],
                                   [a.sum(),b.sum(),abs(a).sum(),p[2].sum()],rtol=2.e-12,atol=3.e-15)
        assert abs(d['spatial_pz']-d['value'])>1.e-10
        assert abs(d['drift_over_initial_l1']*d['initial_l1']-d['drift'])<1.e-14
