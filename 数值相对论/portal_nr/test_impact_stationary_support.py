"""Fixed atlas support, including rows outside the old clock shoulders."""
import numpy as np
from numpy.testing import assert_allclose
if __package__:
    from . import impact_bridge_exterior as ex,impact_stationary_grid as sg
    from . import impact_stationary_support as support,impact_stationary_flow as flow
    from . import impact_stationary_solid as solid
else:
    import impact_bridge_exterior as ex,impact_stationary_grid as sg
    import impact_stationary_support as support,impact_stationary_flow as flow
    import impact_stationary_solid as solid


def test_all_particle_cells_and_adjoint():
    if __package__:from .impact_stationary_full import Full
    else:from impact_stationary_full import Full
    run=Full(resolution=10,azimuth=48)
    g=run.origin.grid
    incoming=run.origin.exterior.graph(0.)
    graph=run.graph
    clock=graph.clock
    # The derivative of a static interpolation must equal interpolation
    # of the full rate, including nonzero cold transport velocities.
    values=graph.exchange([(f.G,f.V) for f in run.fields])
    for f,mask,(G,V) in zip(run.fields,graph.targets,values):
        assert_allclose(G[mask,1:,1:],f.G[mask,1:,1:],atol=2.e-12,rtol=2.e-13)
        assert_allclose(V[mask],f.V[mask],atol=2.e-12,rtol=2.e-13)
    # Cover every possible quadratic receiver, not just the initial
    # 10x10 material labels. No advancing or cold filling of the mesh.
    x=g.xyz[1:-1,1:-1].reshape(-1,3)
    assert graph.support(x)
    assert not graph.support(x)
    assert np.all(graph.deep|graph.active[0]|graph.targets[0])
    assert graph.clock is clock and graph.deep.sum()>incoming.deep.sum()
    assert graph.weight_error<2.e-12
    frame=run.frame
    for batch in np.array_split(g.xyz[graph.deep],10):
        G,dG=frame.spatial(0,batch)
        assert np.isfinite(dG).all()
        assert np.all(np.linalg.inv(G)[:,0,0]<0.)
    rng=np.random.default_rng(537)
    pairs=tuple((rng.normal(size=t.state[0].shape),np.zeros_like(t.state[0]))
                for t in graph.sites)
    U=graph.gather(graph.exchange(pairs)[0][0],pairs)
    S=np.zeros_like(U)
    S[graph.deep]=rng.normal(size=S[graph.deep].shape)
    result=graph.distribute(S)
    left=g.dx**3*np.sum(S*U)
    right=sum(graph.sites[i].dx**3*np.sum(pairs[i][0]*v) for i,v in result.items())
    assert_allclose(left,right,atol=4.e-13,rtol=2.e-13)
    cloud=run.particles
    cloud.support(x)
    S[graph.targets[0]]=rng.normal(size=S[graph.targets[0]].shape)
    U=cloud.gather([a for a,b in pairs])
    result=cloud.distribute(S)
    left=g.dx**3*np.sum(S*U)
    right=sum(graph.sites[i].dx**3*np.sum(pairs[i][0]*v) for i,v in result.items())
    assert_allclose(left,right,atol=4.e-13,rtol=2.e-13)


def test_repeated_inward_lift_changes_spatial_basis():
    r=ex.bg.bridge.Rim(slicing=solid.clock())
    y=np.array([.63,-.61])
    W=support.mp.W(r,0.,y)
    side=np.array([1.,-1.])
    x=np.column_stack((-side*.5,y,-side*(2.*W+.015)))
    J=np.broadcast_to(np.eye(4),(2,4,4)).copy()
    H=np.zeros((2,4,4,4))
    X,J,H=support.continue_disk(r,0.,side,x,J,H)
    assert_allclose(X[:,2],-side*.015,atol=1.e-15)
    k=2.*r.pair.gamma**2*r.pair.v
    _,dy,ddy=r.slicing.profile(y)
    assert np.all(abs(dy)>0.)
    assert_allclose(J[:,3,2],-side*k*dy,atol=1.e-15)
    assert_allclose(H[:,3,2,2],-side*k*ddy,atol=1.e-15)
