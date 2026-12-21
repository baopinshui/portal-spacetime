"""Coordinate deformation, seam transport and moving collar-corner stencils."""
import numpy as np
from numpy.testing import assert_allclose
import pytest

if __package__:
    from . import impact_topology_deformation as td, impact_bridge_exterior as ex
    from . import impact_bridge_exterior_corner as corner
else:
    import impact_topology_deformation as td, impact_bridge_exterior as ex
    import impact_bridge_exterior_corner as corner


@pytest.fixture(scope='module',params=[
    (-.285,8,32,12,7),(.004,10,48,14,9)
],ids=['approach','post-contact'])
def scene(request):
    s,n,nz,guard,layers = request.param
    cut = td.sl.Slicing(td.at.Atlas(core=.042,shoulder=.060),
                        ramp_fraction=.25,overlap=True)
    rim = ex.bg.bridge.Rim(slicing=cut)
    g = ex.bg.Collar(rim,n=n,nz=nz,guard=guard,s=s)
    d = ex.central.Disk(g,layers=layers)
    return ex.Exterior(g,d)


def _difference(fn,h=1.e-5):
    return (fn(-2*h)-8.*fn(-h)+8.*fn(h)-fn(2*h))/(12.*h)


def test_core_twist_and_periodic_seam(scene):
    r = scene.grid.rim
    R = r.pair.R
    U = np.array([[-.285,0.,0.,0.],[-.08,.01,.12,.41],[.004,-.02,-.12,2.18],
                  [-.04,0.,-.67,-.0001],[.0,.215,.17,.0001],[.0,-.21,.16,1.73]])
    Z,J,H = td.deform(U,R)
    assert_allclose(td.undo(Z,R),U,atol=2.e-15)
    assert np.linalg.det(J).min() > .7
    assert np.linalg.cond(J).max() > 8.
    assert np.max(abs(H[:,1:,0,1:])) > .2
    # The native collar remains valid where no laboratory map exists.
    assert not r.meridian(Z[:1,1:])[3].any()
    g,dg = td.field(r,U)
    assert (np.linalg.inv(g)[:,0,0] < 0.).all()
    shift = np.array([0.,0.,0.,2.*np.pi*R])
    assert_allclose(td.deform(U+shift,R)[0],Z+shift,atol=3.e-15)
    gg,dd = td.field(r,U+shift)
    assert_allclose(gg,g,rtol=0.,atol=3.e-13)
    assert_allclose(dd,dg,rtol=0.,atol=2.e-11)
    for i,axis in enumerate(np.eye(4)):
        first = _difference(lambda d:td.deform(U+d*axis,R)[0])
        second = _difference(lambda d:td.deform(U+d*axis,R)[1])
        delta = _difference(lambda d:td.field(r,U+d*axis)[0])
        assert_allclose(first,J[:,:,i],rtol=1.e-8,atol=2.e-9)
        assert_allclose(second,H[:,:,:,i],rtol=1.e-8,atol=2.e-9)
        assert_allclose(delta,dg[:,i],rtol=1.e-8,atol=2.e-8)


@pytest.mark.parametrize('s',[-.285,-.1,0.,.004])
def test_both_disk_images_and_light(scene,s):
    report = td.audit(scene.grid,scene.disk,scene.outward,s)
    assert report['samples'] == 160 and report['cuts'] == 32
    for key in ('clock','event','jacobian','ray','null'):
        assert report[key] < 1.e-12,report
    for key in ('hessian','metric','derivative','acceleration'):
        assert report[key] < 1.e-10,report


def test_real_active_donors(scene):
    graph = scene.graph(scene.s)
    out = td.audit_graph(graph)
    assert out['sources'] == [96]*4
    assert sum(out['moved_sources']) + out['corners'] == out['samples'] == 384
    assert min(out['moved_sources']) > 0 and out['corners'] > 0
    assert out['transverse_clock_term'] > .01
    for key in ('partition','partition_derivative','barycenter','metric',
                'time_derivative','corner_metric'):
        assert out[key] < 1.e-10,out
    assert out['corner_derivative'] < 1.e-8,out
    assert all(not field.any() for tile in graph.sites for field in tile.state)
    assert all(tile.s == scene.s and tile.steps == 0 for tile in graph.sites)


def test_transverse_chain_rule_on_both_ends(scene):
    r = scene.grid.rim
    s = -.02
    P = np.array([[.12,.7,.14],[-.1,-.85,.04]])
    C = np.tile(np.eye(4),(2,1,1))
    C[:,1:,0] = [[.15,-.14,.32],[-.2,.17,-.06]]
    rng = np.random.default_rng(217)
    Y = P[:,None,:]+rng.uniform(-.12,.12,(2,13,3))
    velocity = rng.uniform(-.25,.25,Y.shape)
    def sample(delta):
        p = P+delta*C[:,1:,0]
        y = Y+delta*velocity
        w = td.mp.W(r,s+delta,p[:,1])
        gap = td.mp.W(r,s+delta,y[:,:,1])
        return corner._sheet_coordinates(p,C,y,velocity,.22,w,gap,
                         r.pair.gamma**2*r.pair.v,slicing=r.slicing)
    _,dA,_,dd = sample(0.)
    assert_allclose(_difference(lambda t:sample(t)[0]),dA,rtol=1.e-9,atol=1.e-10)
    assert_allclose(_difference(lambda t:sample(t)[2]),dd,rtol=1.e-9,atol=1.e-10)
