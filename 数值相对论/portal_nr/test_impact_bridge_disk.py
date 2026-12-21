from pathlib import Path
import numpy as np
import pytest
from numpy.testing import assert_allclose
if __package__:
    from . import impact_bridge_disk as d,impact_bridge_coupled as cs
else:
    import impact_bridge_disk as d,impact_bridge_coupled as cs


def make(rim=None,s=-.8):
    g=d.bg.Collar(rim,n=8,nz=16,guard=12,s=s)
    return g,d.Disk(g,layers=7)


def test_radial_overlap_and_axis(tmp_path):
    g,p=make()
    a=d.Joined(g,p)
    info=a.advance(g.s+.001)
    a.commit()
    assert not any(x.any() for x in g.state+p.state)
    assert info['constraint_max']==0. and info['disk_constraint']==0.
    assert p.radial_gap>4.*p.dx
    assert p.active[np.all(p.xyz==0.,axis=-1)].all()
    # A curved core is not a donor for the Cartesian disk. Every point
    # on the actual interface lives on the inward vacuum sheet.
    x=g.xyz[p.inward]@g.basis[1:,1:]
    E,L=d._jacobian(g.rim,x)
    G=g.rim.reference(x)[0]
    J=g.rim.atlas.event(0.,E)[1]
    assert_allclose(G,d.at.tensor(d.at.tensor(d.bg.inc.ETA,J),L),atol=2.e-14)
    assert np.all(x[:,1]<-g.rim.pair.a)
    # A time-only covector is unchanged in both stationary charts.
    # The two directions use independent polynomials and nonzero d_s.
    for k,(c,z) in enumerate(zip(g.state[:2],p.state)):
        c[...,0,0]=(k+1)*1.e-9
        z[...,0,0]=p.active*(2+k)*1.e-9*(1.+(p.xyz**2).sum(axis=-1))
    u,v,m,n=p.exchange(g.s,g.state+p.state)
    for k,(c,z) in enumerate(((u,m),(v,n))):
        assert_allclose(c[p.inward,0,0],(2+k)*1.e-9*(1.+(E*E).sum(axis=-1)),atol=1.e-22)
        assert_allclose(z[p.boundary,0,0],(k+1)*1.e-9,atol=1.e-22)
    a=d.Joined(g,p)
    row=a.advance(g.s+.001)
    a.commit()
    assert row['disk_from_ring']>0. and row['ring_from_disk']>0.
    path=tmp_path/'disk.npz'
    p.save(path)
    clone=d.Disk.load(g,path)
    for x,y in zip(p.state,clone.state):
        np.testing.assert_array_equal(x,y)
    g.s+=1.e-7
    with pytest.raises(ValueError,match='same event'):d.Disk.load(g,path)


@pytest.mark.parametrize('from_disk',[False,True])
def test_one_way_pulse(from_disk):
    g,p=make()
    src=p if from_disk else g
    dst=g if from_disk else p
    if from_disk:
        x=p.xyz
        radius=np.hypot(x[...,0],x[...,1])
        pulse=abs(radius-(p.radius-p.radial_gap))<.18
        pulse&=abs(x[...,2])<.13
    else:
        x=g.xyz@g.basis[1:,1:]
        pulse=(x[...,1]<-.39)&(x[...,1]>-.9)&(abs(x[...,0])<.13)
    src.state[0][...,0,0]=1.e-9*pulse
    assert not any(x.any() for x in dst.state)
    a=d.Joined(g,p)
    a.advance(g.s+.001)
    a.commit()
    assert dst.state[0].any() and dst.state[1].any()
    if from_disk:assert g.state[0][1:-1,1].any()
    else:assert p.state[0][p.active].any()


def test_no_ghost_donor():
    g=d.bg.Collar(n=8,nz=16,guard=6,s=-.8)
    with pytest.raises(ValueError,match='ghost|halo|overlap'):
        d.Disk(g,layers=7)


def test_real_dynamic_disk():
    path=Path(__file__).resolve().parent/'logs'/'common'/'v12'/'inertia15'/'checkpoint_00000100.npz'
    if not path.is_file():pytest.skip('local trajectory unavailable')
    c=cs.impact_solver.Collision.load(path)
    r=d.bg.bridge.Rim(d.at.Atlas.from_throat(c.pair))
    g,p=make(r,c.t)
    bundle=cs.Bundle(g,[c],disk=p)
    row=bundle.advance(1.e-5)
    assert row['left']['disk_source']>0. and row['right']['disk_source']>0.
    assert row['native'][0][0]['parent_impulse']>0.
    assert g.s==p.s==c.t
    assert p.state[0][p.active].any() and p.state[1][p.active].any()
    # The reverse transfer originates far outside the active disk source.
    # The ring already has independent material variations on this step.
    assert row['left']['parent']['ring_from_disk']==0.
