"""Exact FP64 tests for the device contact and thermal-stress kernels."""
from types import SimpleNamespace
import numpy as np
import pytest
if __package__:
    from . import impact_stationary as st, impact_stationary_envelope as env
    from . import impact_stationary_contact_gpu as geo, impact_stationary_heat_gpu as heat
else:
    import impact_stationary as st, impact_stationary_envelope as env
    import impact_stationary_contact_gpu as geo, impact_stationary_heat_gpu as heat


def test_matched_thermal_path_order(monkeypatch):
    rng=np.random.default_rng(431)
    size,nz=23,43
    g=SimpleNamespace(dx=.0625,size=size,nz=nz,origin=np.array([-.7,-.7,0.]),
                      rim=SimpleNamespace(h=.19),G=np.empty((size,size,nz,4,4)))
    x=rng.uniform([3.,3.,0.],[19.,19.,nz],size=(72071,3))
    y=x+rng.uniform(-1.1,1.1,x.shape)
    x[:4]=[[6.5,7.5,3.5],[6.,7.,42.8],[5.,6.,.3],[8.,11.,26.5]]
    y[:4]=[[8.5,9.5,22.5],[6.,7.,43.8],[5.,6.,-.7],[8.,11.,4.5]]
    x,y=g.origin+g.dx*x,g.origin+g.dx*y
    J=rng.normal(size=x.shape)*10.**rng.uniform(-12.,.1,size=(len(x),1))
    J[9::389]=0.
    bonds=[(x,y,J),(y[:117],x[:117],-J[:117])]
    monkeypatch.setenv('PORTAL_NR_V17_BACKEND','reference')
    cpu=st._heat_path(g,bonds)
    gpu=heat.stress(g,bonds)
    assert gpu is not None
    np.testing.assert_array_equal(cpu.view(np.uint64),gpu.view(np.uint64))
    x[-1,2]=-1.
    assert heat.stress(g,bonds) is None


@pytest.mark.parametrize('split',[False,True])
def test_candidates_and_penetration(split):
    rng=np.random.default_rng(331)
    n,nz=10,36
    ids,tri,edges=env._mesh(n,nz)
    idx=np.column_stack(np.unravel_index(ids,(n,n,nz)))
    links=env._corner_links(n,nz)
    for perturb in (0.,.3,.82):
        p=idx+rng.normal(0,perturb,idx.shape)
        side=np.sign(p[:,0]-.5*n)
        use=np.ones(len(ids),np.bool_)
        # Use only continuous lifts. An edge from z=nz-1 back to z=0
        # across the whole chart is not a physical surface primitive.
        faces=tri[np.ptp(p[tri,2],axis=1)<=.5*nz]
        lines=edges[np.ptp(p[edges,2],axis=1)<=.5*nz]
        args=p,faces,lines,use,side,.08,links,split
        actual=geo.items(*args)
        assert actual is not None
        np.testing.assert_array_equal(actual,env._items(*args))
        assert geo.crossing(p,faces,lines,links)==env.trace._cross_depth(p,faces,lines,0,0,links)


def test_dense_overlap_requests_the_growing_host_list():
    # All features in one bin produce more rows than the small device
    # scratch. No incomplete candidate list can escape to the solver.
    ids,faces,lines=env._mesh(5,6)
    x=np.zeros((len(ids),3))
    assert geo.items(x,faces,lines,np.ones(len(x),bool),np.ones(len(x)),.1) is None


def test_tilt_and_degenerate_face():
    x=np.array([[-1.,-1.,0.],[2.,-1.,0.],[-1.,2.,0.],[0.,0.,-.25],[0.,0.,.75]])
    tri=np.array([[0,1,2]])
    edge=np.array([[3,4]])
    assert geo.crossing(x,tri,edge)==.25
    x[1]=x[0]
    x[3:,0]=-1.
    with pytest.raises(ArithmeticError,match='collapsed'):
        geo.crossing(x,tri,edge)

