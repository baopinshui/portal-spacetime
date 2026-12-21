"""Vacuum overlap geometry and seam checks for both asymptotic ends."""
import numpy as np
import pytest

if __package__:
    from .cartesian import forward,inverse
    from .geometry import L,metric
    from .far_chart import distance,MAX_X
else:
    from cartesian import forward,inverse
    from geometry import L,metric
    from far_chart import distance,MAX_X


D=2*np.pi/.18


def _round_trip(x,y,z,r=D):
    x,y,z,r=np.broadcast_arrays(x,y,z,r)
    sheet,X,Y,Z,J=forward(x,y,z,r)
    assert J.shape==x.shape+(3,3)
    assert np.all(np.linalg.det(J)<0.)
    np.testing.assert_array_equal(sheet,(x<0)|((x==0)&(y<0)))
    a,b,c,K=inverse(sheet,X,Y,Z,r)
    assert np.all((0<=c)&(c<2*np.pi*r))
    np.testing.assert_allclose(a,x,rtol=0.,atol=1.e-12)
    np.testing.assert_allclose(b,y,rtol=0.,atol=1.e-12)
    np.testing.assert_allclose(np.exp(1j*c/r),np.exp(1j*z/r),rtol=0.,atol=3.e-14)
    np.testing.assert_allclose(J@K,np.broadcast_to(np.eye(3),J.shape),atol=2.e-12,rtol=0.)
    if r.size and np.all(r==D):
        g=metric(x,y,D)[0][1:,1:]
        np.testing.assert_allclose(J.swapaxes(-2,-1)@J,np.moveaxis(g,(0,1),(-2,-1)),
                                   atol=6.e-13,rtol=3.e-14)


def test_overlap_and_extended_face():
    rng=np.random.default_rng(3482)
    x,y=rng.uniform(-10.,10.,(2,14000))
    use=distance(x,y,D)>=3.
    x,y=x[use],y[use]
    z=rng.uniform(-8.,8.,len(x))*D
    _round_trip(x,y,z)
    x=rng.uniform(-MAX_X,MAX_X,16000)
    y=rng.uniform(-21.,21.,len(x))
    use=(abs(x)>=L)|(abs(y)>=L)
    _round_trip(x[use],y[use],.771*D)
    _round_trip(np.array([MAX_X,-MAX_X])[:,None],np.linspace(-21.,21.,511)[None,:],2.1*D)


def test_seam_and_broadcast():
    x=np.array([-7.,-L,-1.,0.,1.,L,8.])[:,None,None]
    y=np.array([-6.,-L-1.e-10,-L,L,L+1.e-10,6.])[None,:,None]
    z=D*np.array([0.,.01,1.,np.pi,2.*np.pi-1.e-9])
    _round_trip(x,y,z)
    _round_trip(np.array([L,-L,7.,-9.])[:,None],
                np.array([-L+1.e-9,-1.3,0.,1.15,L-1.e-9])[None,:],.19*D)
    _round_trip(2.,-3.,.9, np.array([11.,21.,31.]))
    _round_trip(0.,-6.,2.)


def test_disk_crossing_swaps_end():
    # Fixed X<D and decreasing Z along a straight Cartesian line. On
    # the same y face, x changes sign and the sheet index must change.
    for initial in (0,1):
        xyz=(D-4.,0.)
        h=1.e-5
        x,y,z,K=inverse(initial,*xyz,0.,D)
        assert x==0. and (y>0.)==(initial==0)
        assert forward(x,y,z,D)[0]==initial
        p=inverse(initial,*xyz,h,D)
        m=inverse(1-initial,*xyz,-h,D)
        assert p[0]*m[0]<0 and p[1]*m[1]>0
        np.testing.assert_allclose((np.array(p[:3])-np.array(m[:3]))/(2.*h),K[:,2],
                                   atol=2.e-10,rtol=0.)
    # At rho>D the same sign change of Z crosses no disk.
    a=inverse(0,D+4.,0.,-h,D)
    b=inverse(0,D+4.,0.,h,D)
    assert a[0]==b[0] and a[1]==-b[1]


def test_coordinate_derivatives():
    p=np.array([[4.,.7,2.],[-7.,-.99,5.],[.8,7.,8.],[-1.,-4.,9.],
                [-9.,8.,3.],[-7.,-7.9,-6.],[7.,-4.,3.],[3.15,4.2,8.]])
    sheets,X,Y,Z,J=forward(*p.T,D)
    outer=np.stack([X,Y,Z],axis=-1)
    a,b,c,K=inverse(sheets,*outer.T,D)
    def diff(f,points):
        h=5.e-5
        def deriv(e):
            def val(i):return np.stack(f((points+i*h*e).T),axis=-1)
            return (val(-2)-8.*val(-1)+8.*val(1)-val(2))/(12.*h)
        return np.stack([deriv(e) for e in np.eye(3)],axis=-1)
    np.testing.assert_allclose(J,diff(lambda x:forward(*x,D)[1:4],p),rtol=0.,atol=5.e-10)
    np.testing.assert_allclose(K,diff(lambda x:inverse(sheets,*x,D)[:3],outer),rtol=0.,atol=1.e-9)


def test_no_interior_or_axis():
    with pytest.raises(ValueError):forward(0.,0.,0.,D)
    with pytest.raises(ValueError):inverse(0,D+.3,0.,-.6,D)
    with pytest.raises(ValueError):inverse(1,0.,0.,4.,D)
    with pytest.raises(ValueError):inverse(2,D+4.,0.,0.,D)
    with pytest.raises(ValueError):forward(4.,2*D,0.,D)
    with pytest.raises(ValueError):inverse(0,D+MAX_X+1.,0.,2.,D)
    with pytest.raises(ValueError):forward(4.,np.nan,0.,D)
