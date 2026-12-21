import numpy as np
import pytest
if __package__:
    from . import impact_macro as macro, impact_material as mat, impact_io
    from . import impact_elastic_sequence as seq
else:
    import impact_macro as macro, impact_material as mat, impact_io
    import impact_elastic_sequence as seq


def test_contact_moments_across_substeps():
    e=np.random.default_rng(541).normal(size=(29,5))
    e[7:12,4]=0.
    obs=macro.Observer()
    for part in np.split(e,[1,7,12,23]):
        obs.add(0,part)
    obs.add(1,e[7:12])
    a,b=obs.records()
    assert a['events']==29 and b['events']==5
    assert b['mean_ct_xyz_m'] is None and b['absolute_J']==0.
    for k,v in macro.moments(e).items():
        np.testing.assert_allclose(a[k],v,atol=2.e-15)


def test_moments_preserve_phases_even_at_exact_cancellation():
    ev=np.array([[.00012,0.,0.,0.,2.],[.00024,.001,0.,0.,-1.]])
    def sample(e):
        return dict(chart='central',samples=[dict(t=.00024,stored_heat=[2.,1.])],
                    events=[e,e*[1,1,1,1,-1]])
    row,=macro.compare(sample(ev*[1,1,1,1,1.1]),sample(ev))
    assert row['signed_relative'] is None
    assert row['signed_difference_per_unsigned']==0.
    assert row['cumulative_signed_relative'] is None
    assert row['cumulative_signed_per_unsigned']==0.
    for p in row['phases']:
        assert p['total']==pytest.approx(0.1/3)
        assert p['spacetime']==pytest.approx(.1)
        assert p['heat_relative']==0.


def test_signed_history_orders_both_phases_and_preserves_delayed_balance():
    def sample(t):
        return dict(events=[[[.25,0,0,0,1.]],[[t,0,0,0,-1.]]])
    s=macro.signed_history(sample(.5),sample(.75),1.,2.)
    assert s['cumulative_signed_relative']==.5
    assert s['cumulative_signed_per_unsigned']==.125


def test_no_next_step_kick_in_sample():
    events=np.array([[.1,0,0,0,1.],[.1,0,0,0,2.]])
    first=macro.spatial.through_sample(dict(events=[events]),dict(t=.1,n=[1]),0)
    assert first[:,4].sum()==1.


def test_rate_reduction_and_material_motion():
    m=seq.impact_mesh.Volume(seq.trial.Throat(),seq.grid(.0003,first_fraction=.5))
    rng=np.random.default_rng(405)
    D=np.zeros_like(m.p0)
    D[0,...,0]=1.e-5
    row=macro.motion(m,D,np.zeros_like(m.p0))
    np.testing.assert_allclose(row['momentum_change'],0.)
    np.testing.assert_allclose(row['mean_displacement_m'][0],[[1.e-5,0.,0.]]*2)
    np.testing.assert_allclose(row['mean_displacement_m'][1],0.)
    g=np.broadcast_to(m.g0,(*m.mesh.shape,4,4)).copy()
    g[...,0,2]=g[...,2,0]=.03
    Q=m.q0+rng.normal(size=(*m.mesh.shape,3,3))*1.e-4
    v=m.v0+rng.normal(size=D.shape)*.001
    a=mat.mesh_rates(m,g,Q,v)
    F,det=mat._inverse(Q)
    gamma,gi,beta,a2,_=mat._metric(g)
    lam=np.full((m.mesh.layers,3),m.mesh.pitch)
    lam[:,1],lam[:,2]=m.mesh.tangent,m.widths
    J=(m.hat@F)/lam[...,None]
    rate=np.sum(abs(mat._mv(J,v+beta)),axis=-1)+np.sqrt(
        a2*abs(J@gi@J.swapaxes(-1,-2)).sum(axis=(-2,-1)))
    s=mat._dot(v+beta,mat._mv(gamma,v+beta))
    np.testing.assert_allclose(a,(rate.max(),(a2-s).min(),np.sqrt(s/a2).max(),
                                  (det*m.orientation).min()),rtol=3.e-15)
    Q[0,0,0,0,0,1]*=-1.
    with pytest.raises(ArithmeticError):mat.mesh_rates(m,g,Q,v)


def test_heat_quadrature_never_changes_silently():
    cfg={name:True for name in ('thermal','bonds','mixed','commuting','compatible','conservative')}
    cfg.update(heat_rate=1.)
    old=impact_io._names(cfg)
    cfg.update(heat_length=.0004)
    with pytest.raises(ValueError):impact_io._names(cfg)
    cfg.update(heat_stencil='partial_edge')
    assert old==impact_io._names(cfg)
    with pytest.raises(ValueError):impact_io._names(dict(cfg,heat_length=0.))
