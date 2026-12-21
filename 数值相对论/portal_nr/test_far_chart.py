"""Vacuum orientation, wavefront distance and non-radiative harmonic tail checks."""
import numpy as np
import pytest

if __package__:
    from .geometry import _flat,L,metric
    from .far_chart import validate,clearances,distance,edge_clearances,MAX_X
else:
    from geometry import _flat,L,metric
    from far_chart import validate,clearances,distance,edge_clearances,MAX_X

D = 2*np.pi/.18


def test_certified_range():
    for x,y in [(5.,5.),(24.5,24.5),(27.,21.),(16.,16.)]:
        validate(x,y,D)
    for x,y in [(25.,25.),(MAX_X+.001,6.),(2.,50.),(1.,1.),(np.inf,3.)]:
        with pytest.raises(ValueError):
            validate(x,y,D)
    with pytest.raises(ValueError):
        distance(0.,50.,D)
    with pytest.raises(ValueError):
        distance(MAX_X+1.,0.,D)
    with pytest.raises(ValueError):
        edge_clearances(.1,1.,-10.,10.,D)
    delta = MAX_X-L
    assert 7/8-9*L*delta/(256*np.sqrt(3.))-L/(48*np.sqrt(3.))>.04
    x = np.linspace(-MAX_X,MAX_X,901)[:,None]
    t = np.linspace(0.,D,403)[None,1:]
    bxx = np.where(abs(x)>L,0.,np.cos(x))
    b = np.where(abs(x)>L,abs(x),L-bxx)
    bx = np.where(abs(x)>L,np.sign(x),np.sin(x))
    A,ax,at,_,_,_,B,bx,bt,*_ = _flat(x,t,b,bx,bxx)
    J = ax*bt-at*bx
    assert np.min(J)>.04 and np.min(bt)>0.
    assert np.all(np.sign(A)==np.sign(x))
    print('minimum sampled extended Jacobian',J[B<D].min())


def test_edge_bounds():
    for x,y in [(3.,5.),(4.,24.),(24.5,24.5),(MAX_X,18.),(L,L)]:
        a,b = clearances(x,y,D)
        series = np.linspace(-1.,1.,401)
        for sign in (-1.,1.):
            np.testing.assert_allclose(distance(sign*x,y*series,D).min(),a,atol=1e-14)
            np.testing.assert_allclose(distance(x*series,sign*y,D).min(),b,atol=1e-14)
    xx,yy = np.linspace(-L,L,49)[:,None], np.linspace(-L,L,37)[None]
    assert not np.any(distance(xx,yy,D))
    edges = edge_clearances(-15.,9.,-11.,20.,D)
    np.testing.assert_allclose(edges,[15.-L,9.-L,distance(0.,-11.,D),distance(0.,20.,D)])


def test_eikonal():
    rng = np.random.default_rng(1324)
    x,y = rng.uniform(-24.,24.,(2,8000))
    # Exclude points where the nearest segment changes in the stencil.
    t = distance(x,y,D)
    mask = (t>.05) & (abs(abs(x)-L)>.01) & (abs(abs(y)-L)>.01)
    x,y = x[mask],y[mask]
    g,_ = metric(x,y,D)
    d = .00005
    def grad(a,b):
        return (distance(x+d*a,y+d*b,D)-distance(x-d*a,y-d*b,D))/(2*d)
    v = np.stack([grad(1,0),grad(0,1)])
    inv = np.linalg.inv(g[1:3,1:3].transpose(2,0,1))
    err = abs(np.einsum('ni,nij,nj->n',v.T,inv,v.T)-1.)
    print('eikonal error',err.max())
    assert err.max()<1e-6


def _radius(x,y):
    """Euclidean distance to the local axial origin on a flat side."""
    # In both half-annuli cylindrical coordinates are
    # (rho,z_ax)=(D+|x|cos y, |x|sin y); on the face use (D-B,A).
    face = abs(y)>L
    ray = np.hypot(D+abs(x)*np.cos(y),x*np.sin(y))
    a = x[face]
    t = abs(y[face])-L
    b = np.where(abs(a)<=L,L-np.cos(a),abs(a))
    delta = np.maximum(abs(a)-L,0.)
    H = np.where(abs(a)<=L,b*np.sin(a),a-np.sign(a)*L/2*delta**2*t**2/(delta**2+t**2))
    g = t/np.hypot(1.,2*t)
    ray[face] = np.hypot(D-t-(b-1.)*g,a-H*g*g/2.)
    return ray


def test_coulomb_profile():
    """Check Δ(1/r)=0 away from sources, including large x or y, z-periodic.

    Tests the spatial chart and scale factors only, not an Einstein solution.
    """
    rng = np.random.default_rng(8939)
    x,y = rng.uniform(-23.,23.,(2,1200))
    mask = ((abs(x)>L+.5)|(abs(y)>L+.5)) & (abs(abs(y)-L)>.2)&(abs(abs(x)-L)>.2)
    x,y = x[mask],y[mask]
    G,P = metric(x,y,D)
    inv = np.linalg.inv(G[1:,1:].transpose(2,0,1))
    grad_g = np.zeros((3,3,3,x.size))
    grad_g[:2] = P[:,1:,1:]
    lower = .5*(grad_g.transpose(1,0,2,3)+grad_g.transpose(1,2,0,3)-grad_g)
    connection = np.einsum('nij,nkl,jkln->in',inv,inv,lower)
    def residual(h):
        def f(i,j):
            return 1./_radius(x+i*h,y+j*h)
        lap = (inv[:,0,0]*(f(1,0)-2*f(0,0)+f(-1,0))/h**2+
               inv[:,1,1]*(f(0,1)-2*f(0,0)+f(0,-1))/h**2+
               inv[:,0,1]*(f(1,1)-f(1,-1)-f(-1,1)+f(-1,-1))/(2*h*h)-
               connection[0]*(f(1,0)-f(-1,0))/(2*h)-
               connection[1]*(f(0,1)-f(0,-1))/(2*h))
        return np.sqrt(np.mean(lap*lap))
    err = [residual(h) for h in (.03,.015,.0075)]
    orders = np.log2(np.array(err[:-1])/err[1:])
    print('1/r static chart Laplacian RMS',err,'orders',orders)
    assert np.all(abs(orders-2)<.05)


if __name__=='__main__':
    test_certified_range()
    test_edge_bounds()
    test_eikonal()
    test_coulomb_profile()
