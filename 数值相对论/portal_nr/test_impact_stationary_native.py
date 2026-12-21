"""The bilinear audit keeps actual or inconclusive hits and the raw metric."""
import numpy as np
if __package__:
    from . import impact_stationary_native as native
else:
    import impact_stationary_native as native


def test_hull_separation_and_real_crossing():
    # Two copies of a saddle offset along z. Coarse oppositely chosen
    # diagonals can cross, while the true patches are strictly disjoint.
    a=np.array([[0.,0.,0.],[0.,1.,1.],[1.,0.,1.],[1.,1.,0.]])
    b=a+[0.,0.,.05]
    assert native.separation(a,b,0)==0.
    assert 0.<native.separation(a,b)<=.05
    assert native.separation(a,a)==0.
    assert native.separation(a,b-[0.,0.,.05]+np.array([[0.,0.,q] for q in (-1.,-1.,1.,1.)]))==0.
    assert native._patch([15,0],4,4)==[15,12,3,0]


def test_real_crossing_is_not_excluded():
    x=np.zeros((16,3))
    x[[0,1,4,5]]=[[0.,0.,0.],[0.,1.,0.],[1.,0.,0.],[1.,1.,0.]]
    x[[8,9]]=[[.2,.2,-.3],[.2,.2,.3]]
    faces=np.array([[0,1,4]])
    edges=np.array([[8,9]])
    peak=native.trace._cross_depth(x,faces,edges,0,0)
    assert peak>.1
    assert native.check(x,faces,edges,None,4,2.,peak)==peak


def test_diagonal_crosses_only_the_chord():
    x=np.zeros((16,3))
    x[[0,1,4,5]]=[[0.,0.,0.],[0.,1.,1.],[1.,0.,1.],[1.,1.,0.]]
    x[[8,9,12,13]]=x[[0,1,4,5]]+[0.,0.,.05]
    faces=np.array([[0,1,4]])
    edges=np.array([[8,13]])
    peak=native.trace._cross_depth(x,faces,edges,0,0)
    assert peak>0.
    assert native.check(x,faces,edges,None,4,2.,peak)==0.
    assert native.check(x,faces,edges,None,4,.9,peak)==peak
