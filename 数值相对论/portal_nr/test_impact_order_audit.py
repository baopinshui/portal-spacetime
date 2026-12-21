"""Order audit checks on a small pair of incident vertices."""
import json
import numpy as np
from numpy.testing import assert_allclose,assert_array_equal

if __package__:
    from . import impact_material as mat, impact_order_audit as order
else:
    import impact_material as mat, impact_order_audit as order


def simultaneous(offset=0.):
    # Two distinct points hitting the same triangle, one slowly, one fast.
    x=np.array([[-1.,-1.,0.],[2.,-1.,0.],[-1.,2.,0.],
                [0.,0.,0.],[.125,.125,-offset],[0.,0.,-1.]])
    v=np.zeros_like(x)
    v[3,2]=.2
    v[4,2]=.8
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(6,4,4)).copy()
    mass=mat.mass_terms(g,g[:,1:,1:],np.ones(6),np.zeros((6,3)),np.ones(6))
    P=mat.momentum(g,v,*mass)
    items=np.array([[0,1,2,3,0],[0,1,2,4,0]])
    return (x,v,.01,items,np.array([0.,0.,1.]),P,g,*mass,
            np.ones(6),np.zeros(6),np.zeros((2,3)))


def test_tied_contact():
    args=simultaneous()
    data=order.audit(args,4)
    json.dumps(data,allow_nan=False)
    assert data['tied_impulse_fraction']==1.
    assert data['peak_work_defect']<1.e-13
    a=order.replay(args,[0,1])
    b=order.replay(args,[1,0])
    report=data['reverse']
    assert_allclose(report['heat_total'],abs(a['heat'].sum()-b['heat'].sum())/a['heat'].sum())
    assert_allclose(report['axial'],abs(a['axial']-b['axial'])/a['axial_variation'])
    for old,new in zip(simultaneous(),args):assert_array_equal(old,new)


def test_nearby_clocks_are_not_reordered():
    data=order.audit(simultaneous(1.e-11),4)
    assert data['tied_impulse_fraction']==0.
    assert data['near_impulse_fraction']==1.
    assert all(v==0. for v in data['maximum'].values())


def test_history_follows_its_feature():
    args=simultaneous()
    args[12][:,2]=[1.,-1.]
    a=order.replay(args,[0,1])
    b=order.replay(args,[1,0])
    assert len(a['events'])==1
    assert_array_equal(a['events'],b['events'])


def test_redistribution_does_not_cancel_locally():
    x=np.array([[0.,0.,1.],[0.,0.,-1.]])
    a=dict(heat=np.array([.1,.9]),impulse=x,first=x,axial=0.,axial_variation=0.)
    b=dict(a,heat=a['heat'][::-1],impulse=x[::-1])
    error=order.difference(a,b)
    assert error['heat_total']==error['axial']==error['first_local']==0.
    assert error['heat_local']==1.6 and error['impulse_local']==2.
