"""Device exchange and GH checks with nonzero perturbations and a chart hole."""
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from . import impact_stationary_grid as sg, impact_stationary_atlas_gpu as gpu
    from .impact_stationary_viscosity import FaceOperator
else:
    import impact_stationary_grid as sg, impact_stationary_atlas_gpu as gpu
    from impact_stationary_viscosity import FaceOperator


def _field(r,periodic):
    f=sg.Field.__new__(sg.Field)
    f.chart=int(not periodic)
    f.periodic=periodic
    f.h=.0375
    f.viscosity=1.05
    f.boundary=None
    f.gauge_rate=55.
    f.damping=35.
    f.balance=False
    shape=(7,8,11)
    f.active=np.zeros(shape,bool)
    f.active[1:-1,1:-1,slice(None) if periodic else slice(1,-1)]=True
    f.active[2,3,2]=False
    def tensor(scale):
        t=r.normal(scale=scale,size=shape+(4,4))
        return t+t.swapaxes(-1,-2)
    f.G=tensor(.02)+np.diag([-1.,1.,1.,1.])
    f.V=tensor(.04)
    f.T=np.zeros_like(f.G)
    f.Q=tensor(.01)
    f.matter=np.nonzero(np.any(f.T,axis=(-1,-2)))
    f.cold=f.T[f.matter]
    f.ref=(f.G,f.V,f.T,f.Q)
    if periodic:
        f.lap=sg.StrainLaplacian(f.G)
        f.ref=tuple(sg.bg._periodic(x,1) for x in f.ref)
    return f,(tensor(.001),tensor(.002)),tensor(.003)


def test_exchanged_device_operators():
    r=np.random.default_rng(7632)
    fields,states,sources=zip(_field(r,True),_field(r,False))
    graph=SimpleNamespace(edges=[],targets=[])
    for i,f in enumerate(fields):
        mask=np.zeros_like(f.active)
        mask[2,3,2]=True
        op=sg.FixedTransfer.__new__(sg.FixedTransfer)
        op.src=1-i
        op.dst=np.array([0])
        op.idx=np.ravel_multi_index(([2,3,4],[2,3,4],[5,6,7]),mask.shape)[None,:]
        op.w=np.array([[.3,0.,.7]])
        op.J=np.eye(4)[None]+r.normal(scale=.01,size=(1,4,4))
        graph.edges.append([op])
        graph.targets.append(mask)
    atlas=gpu.Atlas(fields,graph)
    borrowed=sg.ex.Graph.exchange(graph,states)
    for change in (False,True):
        if change:
            for f in fields:
                f.lap=FaceOperator(f.viscosity,f.lap if f.periodic else None,face_max=not f.periodic)
                f.fourth=2.
        d=sg.laplacians(fields,graph,borrowed)
        actual,q=atlas.rates(fields,states,dict(enumerate(sources)))
        for i,f in enumerate(fields):
            ref,info=f.rhs(borrowed[i],sources[i],diffusion=d[i])
            assert info==q[i]
            for x,y in zip(actual[i],ref):
                np.testing.assert_array_equal(x,y)
