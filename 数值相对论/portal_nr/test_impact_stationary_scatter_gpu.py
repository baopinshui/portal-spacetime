"""Thermal loads outside the persistent particle stencil must remain transient."""
from types import SimpleNamespace
import numpy as np
if __package__:
    from . import impact_stationary_scatter_gpu as gpu, impact_bridge_exterior_exchange as ex
else:
    import impact_stationary_scatter_gpu as gpu, impact_bridge_exterior_exchange as ex


def test_transient_loads_and_support_growth():
    r=np.random.default_rng(8364)
    shape=(4,5,6)
    sites=[SimpleNamespace(dx=h,state=[np.empty(shape+(4,4))]) for h in (.1,.15,.06)]
    active=np.ones(shape,bool)
    active[2:]=False
    halo=np.zeros(shape,bool)
    halo[2,:2]=True
    deep=np.zeros(shape,bool)
    deep[3,0]=True
    def edges(mask,src):
        n=mask.sum()
        ids=np.flatnonzero(mask)
        idx=np.column_stack((ids%4,ids%3,ids%6))
        J=np.broadcast_to(np.eye(4),(n,4,4)).copy()
        J[:,0,1]=.173
        return [ex.Transfer(src,np.arange(n),idx,np.tile([.35,-.2,.85],(n,1)),
                            np.zeros((n,3,3)),J,None,sites[src].dx)]
    graph=SimpleNamespace(active=[active],targets=[halo],deep=deep,sites=sites,
                          edges=[edges(halo,1)],inset=edges(deep,2),
                          _extension=lambda mask:edges(mask,1))
    cloud=SimpleNamespace(graph=graph)
    for k in (1,1,2,3):
        x=r.normal(size=shape+(4,4))
        x[3,k]=0.
        saved=graph.deep.copy()
        ref=ex.Graph.distribute(graph,x)
        got=gpu.distribute(cloud,gpu.cp.asarray(x),device=True)
        assert list(ref)==list(got)
        for i,y in got.items():
            np.testing.assert_array_equal(ref[i].view(np.uint64),y.get().view(np.uint64))
        np.testing.assert_array_equal(graph.deep,saved)
        if k==2:
            graph.deep=deep.copy()
            graph.deep[2,2:]=True
            graph.inset=edges(graph.deep,2)
