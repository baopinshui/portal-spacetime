"""Stationary transfer, including duplicate labels and the clock handoff."""
from types import SimpleNamespace
import numpy as np
import pytest
if __package__:
    from . import impact_mesh as mesh,impact_stationary_grid as sg
    from . import impact_stationary_full as full,impact_stationary_matter as matter
else:
    import impact_mesh as mesh,impact_stationary_grid as sg
    import impact_stationary_full as full,impact_stationary_matter as matter


@pytest.mark.parametrize('nz',[1,2,13,48])
def test_deposition_order_with_repeated_donors(nz):
    rng=np.random.default_rng(829)
    n=129
    x=rng.uniform([.5,1.,1.5],[4.3,3.7,nz+2.4],size=(n,3))
    x[1::3]=x[0]
    values=rng.normal(size=(n,4,4))
    origin=np.zeros(3)
    expected=np.zeros((6,6,nz+4,4,4))
    for point,value in zip(x,values):
        index=np.floor(point+.5).astype(int)
        w=[np.array(mesh._weights(t)[0]) for t in point-index]
        weight=w[0][:,None,None]*w[1][None,:,None]*w[2][None,None,:]
        targets=tuple(slice(k-1,k+2) for k in index)
        expected[targets]+=weight[...,None,None]*value
    plain=np.zeros_like(expected)
    mesh.scatter(plain,x,1.,origin,values)
    np.testing.assert_array_equal(plain,expected)
    for k in (0,1,nz+2,nz+3):
        expected[:,:,2+(k-2)%nz]+=expected[:,:,k]
    result=mesh.periodic_deposit((6,6,nz),x,1.,origin,values)
    np.testing.assert_array_equal(result,expected[:,:,2:-2])
    field=rng.normal(size=plain.shape)
    pair=mesh.gather_pair(field,plain,x,1.,origin)
    for source,(a,b) in zip((field,plain),pair):
        only,_=mesh.gather(source,x,1.,origin,True)
        np.testing.assert_array_equal(a,only)
    np.testing.assert_allclose((pair[0][0]*values).sum(),(plain*field).sum(),atol=1.e-12)


def test_frozen_corner_compaction_and_transpose():
    rng=np.random.default_rng(41)
    idx=np.array([7,1,2,1,1])
    live=np.arange(len(idx))
    B=rng.normal(size=(5,4,4))
    op=SimpleNamespace(dst=np.arange(2),J=np.broadcast_to(np.eye(4),(2,4,4)),
                       w=np.array([[.1,0.,.5,.4],[0.,.3,.7,0.]]),
                       dw=np.ones((2,4)),readers=[(0,live,idx,B)],size=6,
                       lookup=np.array([[0,1,2,3],[2,2,3,5]]))
    corner=sg.static_ops([op])[0]
    assert corner.size==4 and op.size==6
    u,w=rng.normal(size=(2,8,4,4))
    a,b=corner.read([(u,w)])
    np.testing.assert_array_equal(a,corner.single([u]))
    for x,y in ((u,a),(w,b)):
        donors=np.zeros((op.size,4,4))
        donors[live]=sg.at.tensor(x[idx],sg.product(B))
        expected=np.einsum('ik,ikab->iab',op.w,donors[op.lookup])
        np.testing.assert_allclose(y,expected,rtol=3.e-15,atol=1.e-14)
    graph=sg.ex.Graph.__new__(sg.ex.Graph)
    site=SimpleNamespace(dx=1.,state=[np.empty((10,1,1,4,4))])
    graph.sites=(site,)
    mask=np.arange(10)[:,None,None]<8
    graph.active=(mask,)
    graph.targets=(~mask,)
    graph.deep=np.zeros_like(mask)
    graph.edges=[[corner]]
    src=np.zeros_like(site.state[0])
    src[~mask]=rng.normal(size=a.shape)
    result=graph.distribute(src)[0]
    np.testing.assert_allclose((result[mask]*u).sum(),(src[~mask]*a).sum(),atol=3.e-14)


def test_static_clock_tilts_cut_and_inertial_zone():
    grid=sg.bg.Collar.__new__(sg.bg.Collar)
    clock=full.solid.clock(core=.009,shoulder=.129,inner=.43,outer=1.67,ramp=.32)
    grid.rim=sg.bg.bridge.Rim(slicing=clock)
    grid.basis=np.diag([1.,1.,1.,2.*np.pi*grid.rim.pair.R/(.0375*168)])
    grid.inv=np.linalg.inv(grid.basis)
    frame=full.Frame(grid,0.)
    frame.axial_ramp=.30
    frame.inertial=1.
    frame.single_bank=True
    x=np.random.default_rng(7435).uniform([-.6,-.6,0.],[.6,.6,6.3],size=(1024,3))
    mask=frame._mask(0,0.,x)
    assert mask.any()
    g,d,_=frame._reference(0,0.,x,False,mask)
    expected=frame._spatial(0,x,False,mask,1.,g,d)
    got=frame.spatial(0,x)
    for a,b in zip(got,expected):np.testing.assert_allclose(a,b,atol=1.e-13,rtol=3.e-15)
    np.testing.assert_array_equal(frame.collar_value(x),got[0])


def test_endpoint_reuses_only_the_fixed_background():
    class Frame:
        calls=0
        def spatial(self,chart,x):
            self.calls+=1
            return np.zeros((len(x),4,4)),np.zeros((len(x),3,4,4))
    frame=Frame()
    z=np.zeros((5,5,5,4,4))
    f=SimpleNamespace(frame=frame,h=1.,site=SimpleNamespace(ring=SimpleNamespace(origin=np.zeros(3))),V=z)
    graph=SimpleNamespace(support=lambda x:False,gather=lambda a:a[0])
    run=SimpleNamespace(particles=graph,graph=None,fields=[f],s=0.)
    x=np.array([[1.,1.,2.],[2.,2.,3.]])
    initial=full.Full.sampler(run,[(z,z)],None)
    np.testing.assert_array_equal(matter._values(initial,0.,x,keep=True),0.)
    new=full.Full.sampler(run,[(z+2,z+3)],None)
    value,derivative=new(.5,x)
    assert frame.calls==1
    np.testing.assert_array_equal(value,3.5)
    np.testing.assert_array_equal(derivative[:,0],3.)
    matter._values(new,1.,x,keep=True)
    new(1.,np.nextafter(x,np.inf))
    assert frame.calls==3
