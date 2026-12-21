"""Geometry, duality and dispersion checks of the optional wall discretization."""
from dataclasses import replace
import numpy as np
from numpy.testing import assert_allclose
import pytest

if __package__:
    from . import impact_elastic_sequence as audit
else:
    import impact_elastic_sequence as audit


@pytest.mark.parametrize('graded',[False,True])
@pytest.mark.parametrize('h',[.0003,.0002,.00015])
def test_contact_extent_and_coverage(graded,h):
    grid=audit.grid(h,graded=graded)
    pair=audit.trial.Throat()
    expanded=audit.trial.impact_expand.plan(pair,grid,audit.TARGET[-1])
    assert grid==expanded
    assert_allclose([grid.widths.sum(),grid.wall_pitch*grid.wall,
                     grid.pitch*grid.positive,grid.tangent*grid.negative],
                    [.0018,.0018,.0288,.312],rtol=1.e-14)
    assert (grid.depth/h)==pytest.approx(.375 if graded else 1.)


@pytest.mark.parametrize('corner',['mixed','cap'])
@pytest.mark.parametrize('graded',[False,True])
def test_affine_patch_and_adjoint(graded,corner):
    grid=replace(audit.grid(.0003,graded=graded,corner=corner),
                 radial_scale=.6,radial_power=1.45,negative=5,positive=4)
    mat=audit.impact_mesh
    v=mat.Volume(audit.trial.Throat(),grid)
    if corner=='cap':
        assert v.Dp[grid.wall,grid.wall-1]==0.
        assert v.Dp[grid.wall-1,grid.wall]!=0.
    rng=np.random.default_rng(801)
    A=.03*rng.normal(size=(3,3))
    D=np.broadcast_to(v.x@A.T,grid.shape+(3,))
    face=np.broadcast_to(v.xface@A.T,grid.surface+(3,))
    assert_allclose(v.gradient(D,face),np.broadcast_to(A@v.q0,v.p0.shape+(3,)),
                    rtol=4.e-11,atol=4.e-14)
    v1=mat.mat.evaluate(v.g0,v.q0+v.gradient(D,face),v.v0,v.w,v.c,v.sgn)
    f,traction=v.volume_force(v1,v.dg0)
    probe=rng.normal(size=D.shape)
    probe_face=rng.normal(size=face.shape)
    q=v.gradient(probe,probe_face)
    dg=np.einsum('...kij,...k->...ij',v.dg0,probe)
    work=((v1.dQ*q).sum((-2,-1))+(v1.dg*dg).sum((-2,-1)))
    direct=(work*v.vol).sum((2,3,4))
    dual=(f*probe*v.vol[...,None]).sum((2,3,4,5))
    dual+=(traction*probe_face).sum((2,3,4))
    assert_allclose(direct,dual,rtol=2.e-12,atol=5.e-17)


def test_separate_surface_and_depth_refinement():
    surface=audit.grid(.0018/6,first_fraction=.5)
    normal=audit.grid(.0018/9,first_fraction=.5)
    combined=audit.grid(.0018/9,first_fraction=.5,surface_h=.0018/6)
    assert combined==replace(surface,layers=normal.layers,depth=normal.depth,
                             normal_widths=normal.normal_widths)
    assert combined==audit.trial.impact_expand.plan(audit.trial.Throat(),combined,audit.TARGET[-1])


def test_wave_operator():
    g=audit.grid(.00015)
    x,D=audit.impact_mesh.normal_grid(g)
    _,old=audit.impact_mesh.normal_grid(replace(g,normal_scheme='sbp'))
    assert_allclose(D.sum(0),old.sum(0),atol=4.e-16)
    assert_allclose(D.sum(1),old.sum(1),atol=4.e-16)
    assert_allclose(D@x,g.widths,rtol=1.e-13)
    i,j=np.nonzero(D)
    assert abs(i-j).max()==2
    data=audit.dispersion(1024)
    assert data['sbp4']['rms_phase_error']<.06
    assert data['sbp4']['max_group_speed']<=1.+1.e-11
    assert data['sbp4']['rms_phase_error']<data['sbp']['rms_phase_error']/6.


def test_cold_jump_and_discrete_impulses():
    j=audit.planar_jump(.8)
    assert (j['incident_stretch']-j['stopped_stretch'])*j['pressure']==pytest.approx(12.8)
    assert j['missing_fraction']==pytest.approx(.10107022586787)
    a=[(.2,-1.),(.4,-1.)]
    b=[(.3,-2.)]
    result=audit.difference(a,b,1.)
    assert result['endpoint_relative_to_fine']==0.
    assert result['relative_L1']==pytest.approx(.2/1.4)


@pytest.mark.parametrize('scheme',['sbp','sbp4'])
def test_cold_planar_compression_is_energy_balanced(scheme):
    step=audit.planar_wave(scheme,targets=(.4,1.,2.))[-1]
    assert step['far_change']==0.
    assert step['hamiltonian_error']<2.e-11
    assert step['impulse_error']<2.e-11
    assert step['mean_pressure']>0.


def test_predictor_and_force_metric_are_same_samples_as_full_reference():
    m=audit.impact_mesh
    grid=replace(audit.grid(.0003),positive=4,negative=4)
    vol=m.Volume(audit.trial.Throat(),grid)
    t=.000174
    rng=np.random.default_rng(321)
    D=rng.normal(size=grid.shape+(3,))*5.e-6
    # Nonzero space-dependent remainder and actual interpolation.
    origin=np.full(3,-.09)
    u=rng.normal(size=(32,32,32,4,4))*1.e-5
    u+=u.swapaxes(-1,-2)
    g,dg,xx,xyz=vol.metric(t,D,u,origin)
    np.testing.assert_array_equal(vol.metric(t,D,u,origin,value_only=True),g)
    a,b=vol.gather(u,xyz.reshape(-1,3),grid.dx,origin)
    a=a.reshape(g.shape)
    b=b.reshape(dg.shape)
    for j,side in enumerate((-1,1)):
        x=vol.x[j]+D[:,j]
        g1,h1,_=m.geom.cold(vol.pair,0.,x,side)
        y=x+2.*t*vol.v0[j]
        g2,h2,_=m.geom.cold(vol.pair,0.,y,-side)
        a[:,j]+=g1+(g2-m.geom.ETA)
        b[:,j]+=h1[...,1:,:,:]+h2[...,1:,:,:]
    np.testing.assert_array_equal(a,g)
    np.testing.assert_array_equal(b,dg)


@pytest.mark.parametrize('fraction',[1.,.5])
def test_exactly_cold_incidence(fraction):
    grid=replace(audit.grid(.0003,first_fraction=fraction),positive=4,negative=5)
    m=audit.impact_mesh.Volume(audit.trial.Throat(),grid)
    m.gather=audit.trial._incoming
    e=audit.trial.law
    y=e.seed(m)
    t=-.00006
    K,aux,_,energy=e.stage(m,t,y,np.zeros(3),None)
    for field in (*K,energy):assert not field.any()
    after,report=e.advance(m,t,y,np.zeros(3),None,t+.000002)
    for field in after:assert not field.any()
    assert sum(report['events'])==0
