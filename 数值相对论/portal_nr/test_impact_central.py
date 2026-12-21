"""Cartesian cusp mesh, coverage, and lossless chart-specific restarts."""
from dataclasses import replace
import numpy as np
import pytest
if __package__:
    from . import impact_mesh as m,impact_throat as throat,launch_pair as launch
else:
    import impact_mesh as m,impact_throat as throat,launch_pair as launch


PAIR=throat.from_pair(m.Pair())
MESH=m.Mesh(pitch=.003,tangent=.014,negative=8,positive=4,layers=7,
            depth=.0003,dx=.006,integrate_weight=True)


def test_cusp_coordinates_and_corner_weight():
    x=np.array([[0.,0.,0.],[0.,-.25,.0003],[.003,.2,.0004],[.01,0.,.00025]])
    for s in (-1.,1.):
        y,J=m.positions(PAIR,s,*x.T)
        np.testing.assert_allclose(np.hypot(y[:,0]-s*PAIR.R,y[:,1])-PAIR.R,x[:,0],atol=4.e-16)
        np.testing.assert_array_equal(y[0],np.zeros(3))
        assert np.all(abs(np.linalg.det(J))>=.59999999)
        for i,e in enumerate(np.eye(3)*1.e-6):
            plus=m.positions(PAIR,s,*(x+e).T)[0]
            minus=m.positions(PAIR,s,*(x-e).T)[0]
            np.testing.assert_allclose((plus-minus)/2.e-6,J[...,i],atol=5.e-10)
    a=m.Volume(PAIR,MESH)
    b=m.Volume(PAIR,replace(MESH,integrate_weight=False))
    assert a.source_error<1.e-10 and b.source_error<1.e-10
    assert np.all(a.w[:,0,:,0]>b.w[:,0,:,0])
    assert a.w.min()>0.
    assert np.max(abs(a.ref.dg.sum(0)-b.ref.dg.sum(0)))<1.e-12
    np.testing.assert_array_equal(a.c,b.c)


def test_throat_clock_enlargement_and_restore(tmp_path):
    c=launch.make(PAIR,MESH,-.00003,.00012)
    domain=launch.impact_enclosure.certificate(c,.00012)
    assert domain['valid'] and domain['incident_isolation_margin_m']>0.
    assert c.xyz[...,1].min()<0.<c.xyz[...,1].max()
    c.state[3][1,0,1,MESH.negative,1,1]=1.e-12
    file=tmp_path/'start.npz'
    c.save(file)
    new=launch._restart(file,.00027)
    assert isinstance(new.pair,throat.Throat)
    assert new.config['chart']=='throat' and new.config['commuting']
    assert new.t==c.t and new.pair==PAIR
    j=new.mesh.negative-c.mesh.negative
    assert j>0
    _,_,P,N,K=c.mesh.shape
    for before,after in [(c.material.p0,new.material.p0),(c.state[3],new.state[3])]:
        np.testing.assert_array_equal(before,after[:,:,:P,j:j+N,:K])
    with pytest.raises(ValueError):
        launch.make(PAIR,replace(MESH,tangent=0.),0.,.00012)


def test_lab_coverage_does_not_promise_a_whole_collision():
    pair=m.Pair()
    with pytest.raises(ValueError,match='chart'):
        launch.make(pair,m.Mesh(),0.,pair.center_time-pair.contact)
