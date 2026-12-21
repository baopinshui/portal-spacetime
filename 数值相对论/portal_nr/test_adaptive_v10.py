"""Check the production collar against the synchronous v10 research operator."""
import numpy as np
import pytest
import adaptive_v10 as v10
import control, subcycle, tangent
from test_tangent import _lab
from solver import cp


def test_activation_and_unequal_knots():
    cfg=v10.settings()
    assert [v10.activation(x,cfg) for x in (0.,.01,.0225,.035,.5)]==pytest.approx([0,0,.5,1,1])
    with pytest.raises(FloatingPointError):v10.activation(float('nan'),cfg)
    ts=np.array([-2.8,-1.9,-.8,0.])
    for offset in (0.,.25,.59):
        w=v10.weights(ts,.75,offset)
        for k in range(1,4):
            assert np.dot(w,ts[:-1]**k)==pytest.approx(.75*k*offset**(k-1),abs=1.e-13)


def test_compact_synchronous_and_accumulated_rhs():
    s=_lab()
    q=s.mesh
    rng=np.random.default_rng(17)
    s.U.set(1.e-5*rng.normal(size=s.U.shape))
    cfg=v10.settings()
    a=v10.Adaptive(s,cfg)
    assert a.probe.nbytes+sum(x.nbytes for x in a.samples)==v10.device_bytes(q)
    ref=tangent.Tangent.split(s)
    s.stage(measure_cfl=True)
    now=q.info['times'][-1]
    x,y,u,v,*_=v10.layout(q)
    for j in (-3.1,-1.9,-1.):
        # Distinct, nonuniform knots exercise the stress derivative.
        data=s.T.get()+j*1.e-6*rng.normal(size=s.T.shape)
        ref.knots.append(now+j*s.dt)
        ref.samples.append(cp.asarray(data))
        a.knots.append(now+j*s.dt)
        a.samples.append(a.samples.pop(0))
        a.samples[-1].set(np.ascontiguousarray(data[:,x:y,u:v]).ravel())
    protected=s.U,s.Gacc[:10],s.M,s.Macc,s.T
    before=[z.get() for z in protected]
    base=s.Gacc.get()
    ref.correct()
    expected=s.Gacc.get()
    s.Gacc.set(base)
    s.force_stats['force_ratio']=.04
    a.prepare(False)
    assert a.strength==1.
    for z,y0 in zip(protected,before):np.testing.assert_array_equal(z.get(),y0)
    assert np.max(abs(expected-base))>1.e-8
    np.testing.assert_allclose(s.Gacc.get(),expected,rtol=2.e-9,atol=3.e-11)
    for k,b,t in subcycle.RK[1:]:
        old=s.Gacc.get()
        a.remember()
        s.stage(0.,offset=t*s.dt)
        ref.correct(offset=t*s.dt)
        expected=s.Gacc.get()+k*old
        s.Gacc.set(old)
        s.stage(k,offset=t*s.dt)
        a.correct(k,t*s.dt)
        np.testing.assert_allclose(s.Gacc.get(),expected,rtol=2.e-9,atol=3.e-11)


def test_warmup_and_inactive_path():
    s=_lab()
    q=s.mesh
    q.info['continuous']['adaptive_v10']=v10.settings()
    local=subcycle.Subcycle(s,adaptive_cfl=True)
    for i in range(6):
        local.stage(check=True)
        diag={}
        control.prepare(local,diag)
        assert diag['v10_knots']==min(i+1,4)
        assert diag['v10_weight']==0.
        q.info['times'].append(q.info['times'][-1]+s.dt)
        local.evolve(prepared=True,pair=local.clock_pair_safe)
    assert abs(s.M.get()).max()<2.e-12
    assert abs(s.U.get()).max()<2.e-12

