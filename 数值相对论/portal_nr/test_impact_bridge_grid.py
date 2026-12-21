from pathlib import Path
import numpy as np
import pytest
from numpy.testing import assert_allclose
if __package__:
    from . import impact_bridge_grid as b, impact_bridge_study as study
    from . import impact_atlas_resample as rs,impact_atlas_transfer as tr
else:
    import impact_bridge_grid as b,impact_bridge_study as study
    import impact_atlas_resample as rs,impact_atlas_transfer as tr


def test_signed_zero_and_virtual_work(tmp_path):
    q=b.Collar(n=6,nz=4,guard=3)
    a=b.Banks(q)
    info=a.advance(.0005)
    assert info['constraint_max']==0. and info['displacement']==0.
    q=a.commit()
    assert not any(x.any() for x in q.state)
    m=q.ring
    assert m.source_error<1.e-11
    rng=np.random.default_rng(8)
    z=rng.normal(size=q.state[2].shape)
    # The angular transpose must also be exact across the azimuthal seam.
    G=m.gradient(z)
    DG=np.zeros_like(m.dg0)
    left=(m.force(m.ref,DG)*z*m.vol[...,None]).sum()
    right=(m.ref.dQ*G*m.vol[...,None,None]).sum()
    assert_allclose(left,right,atol=1.e-13)
    with pytest.raises(ValueError,match='coverage|grid|guard|cells'):
        b.Collar(n=2)


def test_changed_basis_equals_unpartitioned_two_steps(tmp_path):
    q=b.Collar(n=8,nz=4,guard=4,s=-.75)
    a=b.Collar(n=8,nz=4,guard=4,s=q.s)
    rng=np.random.default_rng(7)
    for left,right in zip(q.state,a.state):
        left[:]=rng.normal(size=left.shape)*1.e-9
        if left.ndim==5 and left.shape[-1]==4:
            left+=left.swapaxes(-1,-2).copy()
        right[:]=left
    stitched=b.Banks(a)
    for end in (-.749,-.748):
        q.advance(end)
        stitched.advance(end)
    r=stitched.commit()
    for u,v in zip(q.state,r.state):
        assert_allclose(u,v,rtol=2.e-9,atol=2.e-13)
    f=tmp_path/'s.npz'
    r.save(f)
    clone=b.Collar.load(f)
    for a in (r,clone):
        a.advance(-.747)
    for u,v in zip(r.state,clone.state):
        np.testing.assert_array_equal(u,v)


def test_cold_emission_to_lab():
    q=b.Collar(n=8,nz=2,guard=4,s=-.8)
    for host in (-1,1):
        x=np.array([[.23*host,-.245,2.43],[.19*host,-.26,.01]])
        E,g,d=q.emit(x,host)
        G,D,_=b.inc.cold(q.rim.pair,E[:,0]-q.rim.pair.contact,E[:,1:],host)
        assert_allclose(g,G,atol=1.e-13)
        assert_allclose(d,D,atol=1.e-11)
        x[:,2]+=2.*np.pi*q.rim.pair.R
        assert_allclose(q.emit(x,host)[1],G,atol=1.e-13)


def test_actual_exterior_bank_overlap():
    path=Path(__file__).parent/'logs'/'common'/'face_out'/'checkpoint_00000090.npz'
    if not path.is_file():pytest.skip('local checkpoint unavailable')
    c=study.impact_solver.Collision.load(path)
    report=study.receive(c)
    for value in report.values():
        assert value['owned']>0 and value['other']>1.e-6 and value['u']>0.
        assert value['error']<1.e-15 and value['derivative']<1.e-13
        assert value['owned_error']<1.e-23 and value['owned_derivative']<1.e-20


def test_no_interpolation_across_discrete_impulses():
    m=study.impact_solver.Mesh(.003,6,.0003,5,16,.006,0.,.014,True,
                               wall=3,surface_quadrature=True,normal_inertia=True)
    a=b.at.Atlas()
    c=study.impact_solver.Collision(a.throat,m,t=-.00002,compatible=True,bonds=True,
                               commuting=True,mixed=True)
    def pack():return tr.send(tr.capture(c,a),a)
    L=pack()
    c.t+=.00001
    c.step+=1
    R=pack()
    with pytest.raises(ValueError,match='reports'):
        rs.Slab(L,R,a)
    with pytest.raises(ValueError,match='discrete impact'):
        rs.Slab(L,R,a,advances=[dict(dt=.00001,impact_events=[1,0])])
    slab=rs.Slab(L,R,a,advances=[dict(dt=.00001,analytic_incoming=True)])
    assert slab.counts['common']==np.prod(c.mesh.shape)
