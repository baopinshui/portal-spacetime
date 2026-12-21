"""Physical volume and time bounds on warped trilinear elements."""
import numpy as np
import pytest
if __package__:
    from . import impact_stationary_solid as ss
else:
    import impact_stationary_solid as ss


def _turn(cosine):
    """Two cross sections related by a rotation, including the return seam."""
    x,y,z=np.indices((2,2,2),dtype=float)
    sine=np.sqrt(1.-cosine*cosine)
    d=np.zeros((1,2,2,2,3))
    d[0,...,0]=z*((cosine-1.)*x-sine*y)
    d[0,...,1]=z*(sine*x+(cosine-1.)*y)
    v=np.zeros_like(d)
    v[0,...,0]=-z*x
    v[0,...,1]=-z*y
    return ss._cells(d,v,np.array([0.,1.]),1.)


@pytest.mark.parametrize('cosine',[1.e-12,0.,-1.e-12,-.25])
def test_twisted_cell_is_regular_when_middle_control_crosses_zero(cosine):
    # det(z)=(1-z)^2+2*cos(theta)*z*(1-z)+z^2. The middle control
    # vanishes at a quarter turn but the minimum there is one half.
    bound,corner,rate=_turn(cosine)
    assert corner==pytest.approx(1.,abs=2.e-15)
    assert bound==pytest.approx(.5*(1.+cosine),abs=2.e-15)
    assert .5<rate<2.


def test_true_interior_fold_with_positive_corners_is_detected():
    with pytest.raises(ArithmeticError,match='folded trilinear'):_turn(-1.)


@pytest.mark.parametrize('axis',[0,1,2])
def test_subcell_sign_is_checked_between_midpoint_and_corner(axis):
    # A genuine fold at 1/4 can evade sampling at 0, 1/2 and 1.
    c=.25
    q=np.array([c*c,c*c-c,(1.-c)**2])
    p=np.zeros((27,4))
    p[:,0]=q[np.indices((3,3,3))[axis].ravel()]
    p[:,1]=-1.
    d=2.**-20
    p[:,0]+=d
    bound,rate=ss._certificate(p,np.empty((125,4)))
    assert bound==pytest.approx(d,abs=1.e-15)
    assert rate==pytest.approx(1./d)
    p[:,0]-=2.*d
    with pytest.raises(ArithmeticError,match='folded trilinear'):
        ss._certificate(p,np.empty((125,4)))
