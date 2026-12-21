import numpy as np
import pytest
if __package__:
    from . import impact_dynamic as dy,impact_blocks as op,impact_atlas_restart as ar
else:
    import impact_dynamic as dy,impact_blocks as op,impact_atlas_restart as ar


def central(analytic=True):
    m=ar.solver.Mesh(.003,6,.0003,4,13,.006,0.,.010,True,'sbp',.025,4,
                     np.deg2rad(8.),radial_scale=1.3,radial_power=.85,
                     wall_spacing=.0003,surface_quadrature=True,normal_inertia=True)
    return ar.solver.Collision(ar.tr.Atlas().throat,m,t=0.,compatible=True,
                 bonds=True,commuting=True,mixed=True,analytic=analytic)


@pytest.mark.parametrize('analytic',[True,False])
def test_linear_predictor(analytic):
    c=central(analytic)
    rng=np.random.default_rng(91)
    for f in c.state[:2]:
        a=1.e-8*rng.normal(size=f.shape)
        f[:]=a+a.swapaxes(-1,-2)
    g,gt=c.metric()
    refs=c.references(c.t)
    d=np.zeros_like(g)
    J=d[...,1:,1:]
    a=rng.normal(size=J[2:-2,2:-2,2:-2].shape)*.012
    J[2:-2,2:-2,2:-2]=a+a.swapaxes(-1,-2)
    def full(source):
        T,_,dm=op.flux(c,g,gt,source,c.state[4],*refs)
        return op.rhs(c,g,gt,T,*refs)[0],dm,np.diagonal(source[...,1:,1:],axis1=-2,axis2=-1)
    for y,y0,increment in zip(full(d),full(np.zeros_like(d)),dy.response(c,J)):
        np.testing.assert_allclose(y-y0,increment,rtol=1.e-11,atol=1.e-12)


def test_exchange_and_resume(tmp_path):
    c=central()
    c.trace_monitor=True
    r=c.advance(.000001,cfl=.14)
    assert min(r['impact_events'])>0 and r['impact_energy_defect']<1.e-11
    assert all(x.any() for x in c.state)
    c.save(tmp_path/'a.npz')
    rest=ar.solver.Collision.load(tmp_path/'a.npz')
    joined=ar.join(ar.split(c))
    for m in (c,rest,joined):
        assert m.mesh.normal_inertia and m.state[-1].shape[-1]==3
        m.advance(.000002,cfl=.14)
        assert m.report()['instant_face_speed']<1.
    for a,b,d in zip(c.state,rest.state,joined.state):
        np.testing.assert_array_equal(a,b)
        np.testing.assert_allclose(a,d,rtol=1.e-10,atol=5.e-13)
