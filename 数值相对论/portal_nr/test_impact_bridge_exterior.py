import time
from pathlib import Path
import numpy as np
from numpy.testing import assert_allclose
import pytest
if __package__:
    from . import impact_bridge_exterior as ext
else:
    import impact_bridge_exterior as ext


def make(s=-.285):
    g=ext.bg.Collar(n=10,nz=48,guard=14,s=s)
    d=ext.central.Disk(g,layers=9)
    e=ext.Exterior(g,d)
    return g,d,e


def test_exterior_clock_and_both_faces():
    g,d,e=make()
    r=g.rim
    w=np.linspace(-1.96,1.96,247)
    h=1.e-6
    m=ext.mapping
    x,A,B,C=m.jets(r,g.s,w)
    assert_allclose(np.linalg.det(A),1.,atol=5.e-15)
    minus=m.jets(r,g.s-h,w)
    plus=m.jets(r,g.s+h,w)
    for i,exact in ((1,B),(2,C)):
        assert_allclose((plus[i]-minus[i])/(2.*h),exact,atol=2.e-7,rtol=2.e-7)
    for i,q in enumerate((0,3)):
        assert_allclose((plus[0][i]-minus[0][i])/(2.*h),A[:,q,0],atol=2.e-9)
    for disk in (d,e.outward):
        X=g.xyz[disk.inward]@g.basis[1:,1:]
        Y,L=ext.central._jacobian(r,X,disk.outward)
        J=ext.central._face_event(r,Y,disk.outward)[1]
        G=r.reference(X)[0]
        assert_allclose(G,ext.bg.at.tensor(ext.bg.at.tensor(ext.bg.inc.ETA,J),L),atol=2.e-14)
    with pytest.raises(ValueError,match='clock ramps'):
        m.jets(r,0.,w)


def test_laboratory_jet_and_sommerfeld():
    g,d,e=make()
    # A point on the Cartesian exterior, well away from either excision.
    x=np.array([[3.60,2.50,0.]])
    assert e.contains(e.s,x)[0]
    assert not e.contains(e.s,[[0.,np.sqrt(3.),0.]])[0]
    Y=e.xyz
    u,v=e.state
    u[...,1,1]=1.e-9*(2.*Y[...,0]-Y[...,1]+Y[...,2])
    v[...,1,1]=3.e-9
    a,j=e.sample(e.s,x,jet=True)
    assert_allclose(a[0,1,1],4.70e-9,atol=1.e-22)
    gamma=g.rim.pair.gamma
    assert_allclose(j[0,:,1,1],1.e-9*np.array([3./gamma,2.,-1.,gamma]),atol=1.e-21)
    acc=np.zeros_like(u)
    e.radiation(e.G,v,acc)
    assert (acc[e.far,1,1]<0.).all() and not acc[~e.far].any()


def test_exact_incident_on_all_four_domains():
    g,d,e=make()
    j=e.joined(g,d)
    for i,edges in enumerate(j.graph.edges):
        ids=np.concatenate([q.dst for q in edges])
        np.testing.assert_array_equal(np.sort(ids),np.arange(j.graph.targets[i].sum()))
        assert not (j.graph.active[i]&j.graph.targets[i]).any()
        for q in edges:
            if hasattr(q,'src'):
                assert j.graph.active[q.src].ravel()[q.idx].all()
            else:
                assert q.w.min()>=0.
                assert_allclose(q.w.sum(axis=1),1.,atol=1.e-11)
                assert_allclose(q.dw.sum(axis=1),0.,atol=1.e-9)
    row=j.advance(j.s+.0001)
    j.commit()
    assert not any(x.any() for x in j.state)
    for k,v in row.items():
        if k.endswith('_constraint') or k in ('gauge_max','constraint_max'):assert v==0.


def pulse(graph,source,receiver,amplitude):
    op=next(x for x in graph.edges[receiver] if getattr(x,'src',-1)==source)
    tile=graph.sites[source]
    i=len(op.idx)//4
    p=tile.xyz.reshape(-1,3)[op.idx[i,op.w[i].argmax()]]
    r2=((tile.xyz-p)**2).sum(axis=-1)/(.16**2)
    a=tile.state[0]
    a[...,1,2]+=amplitude*np.where(r2<1.,(1.-r2)**4,0.)*graph.active[source]
    a[...,2,1]=a[...,1,2]


def test_incoming_live_pulse_and_restart():
    root=Path(__file__).resolve().parent/'logs'/'common'
    g,d,e=make()
    j=e.joined(g,d)
    for k in range(3):pulse(j.graph,3,k,(k+1)*1.e-8)
    assert not any(x.any() for x in j.state[:8])
    j.advance(j.s+1.e-4)
    j.commit()
    for k in (0,1,2):
        assert all(x[j.graph.active[k]].any() for x in j.graph.sites[k].state[:2])
    dst=root/f'ext_test_{time.time_ns()}'
    dst.mkdir()
    try:
        g.save(dst/'g.npz')
        d.save(dst/'d.npz')
        e.save(dst/'e.npz')
        G=ext.bg.Collar.load(dst/'g.npz')
        D=ext.central.Disk.load(G,dst/'d.npz')
        E=ext.load(G,D,dst/'e.npz')
        clone=E.joined(G,D)
        for run in (j,clone):
            row=run.advance(run.s+1.e-4)
            run.commit()
            assert row['exterior_incoming']>0.
        for a,b in zip(j.state,clone.state):
            np.testing.assert_array_equal(a,b)
    finally:
        for name in ('g.npz','d.npz','e.npz'):(dst/name).unlink(missing_ok=True)
        dst.rmdir()


def test_outgoing_live_pulse():
    g,d,e=make()
    j=e.joined(g,d)
    for k in range(3):pulse(j.graph,k,3,(k+1)*1.e-8)
    assert not any(x.any() for x in e.state)
    row=j.advance(j.s+1.e-4)
    j.commit()
    assert row['exterior_incoming']>0.
    assert all(x[j.graph.active[3]].any() for x in e.state)
