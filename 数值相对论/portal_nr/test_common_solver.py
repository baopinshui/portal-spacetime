"""Short CUDA checks on the moving pair, without checkpoints or production output."""
import numpy as np
import pytest

if __package__:
    from . import common_solver as cs, constraints
else:
    import common_solver as cs
    import constraints


def test_resolved_equilibrium_and_exact_continuation():
    c=cs.Common()
    s=c.s
    stress=s.T.get()
    c.step()
    r=c.report()
    assert r['step']==1 and r['tau']==s.dt and r['zero_vacuum_stages']==0
    assert 0.<r['courant']<.44 and r['Qn']<1.e-12
    assert r['gauge_outer']==0. and r['gap_m']>0.
    assert all(r[k]==0. for k in ('interior_peak','matter_peak','exterior_peak','guard_peak'))
    np.testing.assert_array_equal(stress,s.T.get())
    # Independent spatial Einstein projection with nonzero material source.
    d=constraints.check(s.U.get(),stress,s.mesh.info,stride=4)
    assert d['source_rms']>0. and d['interface_samples']>0
    assert d['gauge_max']<1.e-12 and d['constraint_max']<1.e-12
    c.step(exact_vacuum=True)
    assert c.zero_stages==3 and s.step==2 and c.tau==2*s.dt
    assert s.mesh.info['times']==[0.,s.dt,2*s.dt]
    cs.require_zero(c.ext.u,c.ext.acc,s.U,s.M,*c.history)


def test_null_cone_plan_matches_gpu():
    c=cs.Common()
    e=c.ext
    for f in (0.,.5,.9):
        t=e.width*f/c.pair.v
        e.evaluate(t,c.s.dt,0.,c.s.fail,measure=True)
        c.s._check('CFL preflight')
        assert e.background_courant(t,c.s.dt)==pytest.approx(float(e.monitor.max().get()),rel=1.e-13)
    assert np.isinf(e.background_courant(c.pair.contact_tau,c.s.dt))


def test_exact_continuation_rejects_even_tiny_data_before_writing():
    c=cs.Common()
    s=c.s
    for field in (s.U,s.M,c.ext.u,c.ext.acc,*c.history):
        last=field.reshape(-1)[-1:]
        signal=np.array([-2.**-200])
        last.set(signal)
        with pytest.raises(ArithmeticError,match='nonzero'):
            c.step(exact_vacuum=True)
        np.testing.assert_array_equal(last.get(),signal)
        assert c.tau==s.step==c.zero_stages==0 and s.mesh.info['times']==[0.]
        last.set(np.zeros(1))


def test_resolved_vacuum_evolves_nonzero_velocity():
    c=cs.Common()
    e=c.ext
    L=e.layout
    i=np.ravel_multi_index(tuple(n//2 for n in L.shape),L.shape)
    assert i in L.active
    # Localized d_tau g_xy tests the time update, without seeding the collar.
    amplitude=1.e-7
    e.u[15,i:i+1].set(np.array([amplitude]))
    c.step()
    dg=e.u[5,i:i+1].get()[0]
    assert dg==pytest.approx(c.s.dt*amplitude,rel=.01,abs=0.)
    assert 0.<e.u[15,i:i+1].get()[0]<amplitude
    assert c.zero_stages==0
    cs.require_zero(c.s.U,c.s.M)


def test_vacuum_cut_tensor_pull_both_directions():
    p=cs.space.Pair()
    e=cs.Vacuum(p,None)
    L=e.layout
    dst,src,_,through=L.halo
    rows,cols=np.triu_indices(4)
    packed=np.arange(1.,21.).reshape(2,10)*1.e-8
    data=np.empty((2,4,4))
    data[:,rows,cols]=data[:,cols,rows]=packed
    # Test the two velocity signs, and identity pulls outside the disks.
    for sigma,cut in zip((-1,1),L.cuts):
        for cross in (True,False):
            ids=np.flatnonzero((dst%len(L.w)==cut)&(through==cross)&np.isin(src,L.active))
            k=ids[len(ids)//2]
            a,b=src[k],dst[k]
            for j,value in enumerate(packed.ravel()):
                e.u[j,a:a+1].set(np.array([value]))
            e.halos()
            got=np.array([e.u[j,b:b+1].get()[0] for j in range(20)])
            J=np.eye(4)
            if cross:
                J[0,0]=J[3,3]=(1+p.v**2)/(1-p.v**2)
                J[0,3]=J[3,0]=2*sigma*p.v/(1-p.v**2)
            expected=(J.T@data@J)[:,rows,cols].ravel()
            np.testing.assert_allclose(got,expected,rtol=1.e-14,atol=1.e-21)
