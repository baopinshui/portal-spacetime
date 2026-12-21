"""Short tests of the optional compressive heating operator."""
import numpy as np
from numpy.testing import assert_allclose,assert_array_equal
import pytest

if __package__:
    from . import impact_material as mat,impact_heat_wave as wave,impact_compression as cmp
else:
    import impact_material as mat,impact_heat_wave as wave,impact_compression as cmp


def _points():
    rng=np.random.default_rng(1357)
    shape=(4,5,6)
    x=np.indices((2,*shape)).reshape((4,-1)).T[:,1:].astype(float)
    x+=rng.uniform(-.13,.13,x.shape)
    x=x@np.array([[1.,.1,0.],[.4,.2,.04],[.01,.002,.03]])
    m=10.**rng.uniform(-3.,3.,len(x))
    m[::13]=0.
    return rng,shape,x,m


def test_affine_inertial_and_expanding():
    rng,shape,x,m=_points()
    for v in [np.full_like(x,.43),x@rng.normal(size=(3,3))*.04+[.01,-.04,.07]]:
        I,Q,E=cmp.impulses(x,v,np.ones(len(x)),m,shape,.25,True,0.)
        for a in (I,Q,E):assert_array_equal(a,0.)
    x=np.zeros((10,3))
    x[:,2]=np.linspace(-1.,1.,10)
    for axis,amplitude in ((2,.3),(0,.5)):
        v=np.zeros_like(x)
        v[:,axis]=amplitude*np.sign(x[:,2])
        I,Q,E=cmp.impulses(x,v,np.ones(10),np.ones(10),(1,1,10),.2,True,0.)
        for a in (I,Q,E):assert_array_equal(a,0.)


@pytest.mark.parametrize('rate_dt',[1.e-10,.05,100.])
def test_budget_and_edges(rate_dt):
    rng,shape,x,m=_points()
    v=rng.uniform(-.4,.4,x.shape)
    I,Q,E=cmp.impulses(x,v,np.ones(len(x)),m,shape,rate_dt,True,0.)
    assert (Q>=0.).all() and Q.sum()>0.
    assert np.all(m*mat._dot(I,I)<=Q*(1.+1.e-14))
    assert_array_equal(I[m==0.],0.)
    assert_array_equal(Q[m==0.],0.)
    net=E.sum(axis=1)
    for a,stride in enumerate((shape[1]*shape[2],shape[2],1)):
        net[stride:]-=E[:-stride,a]
    assert_allclose(net,I,atol=1.e-14)
    for part in np.array_split(np.arange(len(x)),2):
        assert_allclose(I[part].sum(axis=0),0.,atol=1.e-13)
        assert_allclose(np.cross(x[part],I[part]).sum(axis=0),0.,atol=1.e-13)
        assert_allclose(-mat._dot(v[part],I[part]).sum(),Q[part].sum(),rtol=1.e-13)


def test_wrapped_line():
    x=np.zeros((12,3))
    x[:,2]=np.arange(12)
    v=np.zeros_like(x)
    v[:,2]=np.where(x[:,2]<6.,-.4,.4)
    I,Q,E=cmp.impulses(x,v,np.ones(12),np.ones(12),(1,1,12),.2,True,12.)
    assert Q[0]>0. and Q[-1]>0.
    assert_array_equal(Q[1:-1],0.)
    assert_array_equal(I[0],-E[-1,2])
    assert_array_equal(I[-1],E[-1,2])


def _front(n,U,coeff):
    # One planar shock in each independent branch, initialized at the
    # exact upstream/downstream states of the homogeneous w=1, c=0 law.
    # Conservation gives (1-b²)(a-b) = 4 U² b/a for downstream stretch b.
    # Here h is the reference volume per unit area, dt/h is fixed.
    h=1./n
    dt=.1*h
    a=np.sqrt(1.-U*U)
    roots=np.roots([1.,-a-4.*U*U/a,-1.,a])
    b,=[x for x in roots if 0.<x<a]
    e=12./a-6.-3./b-3.*b
    speed=U/(a-b)
    i=np.arange(2*n)%n-n//2
    old=np.where(i<0,e,0.)
    stretch=np.where(i<0,b,a)
    x=np.zeros((2*n,3))
    x[:,2]=(i+.5)*h*stretch
    Q=np.broadcast_to(np.eye(3),(2*n,3,3)).copy()
    Q[:,2,2]=stretch
    v=np.zeros_like(x)
    v[i>=0,2]=-U
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(2*n,4,4)).copy()
    args=np.ones(2*n),np.zeros_like(x),np.ones(2*n)
    D,B,R=mat.mass_terms(g,Q,*args,heat=old)
    pre=mat.evaluate(g,Q,v,*args,heat=old)
    P=pre.p
    report={}
    dp,added,dH,edges=wave._step(g,P,D,B,R,np.zeros_like(x),np.full(2*n,h),x,
                                (1,1,n),coeff*dt,True,report,operator=cmp.impulses)
    assert np.all(added>=0.) and np.count_nonzero(added)==4
    assert np.count_nonzero(edges)==2
    assert report['energy_error']<1.e-13 and report['momentum_error']<1.e-13
    w=mat.invert(g,P+dp,D,B,R+added)
    post=mat.evaluate(g,Q,w,*args,heat=old+added)
    delta=h*(mat._dot(post.p,w)-post.L-mat._dot(P,v)+pre.L)
    assert_allclose(delta,dH,atol=1.e-14)
    assert_allclose(delta.sum(),0.,atol=1.e-14)
    assert_allclose(h*(post.p-P).sum(axis=0),0.,atol=1.e-14)
    return np.sum(added[:n])*h/dt,speed*e


@pytest.mark.parametrize('speed',[.5,.8,.95])
def test_plane_front_rate(speed):
    # This is a test of instantaneous heating at a prescribed jump,
    # not a claim that propagation or the full solution has converged.
    data=np.array([_front(n,speed,.4) for n in (8,16,32,64)])
    assert_allclose(data[:,0],data[0,0],rtol=1.e-13)
    assert data[0,0]>0. and data[0,1]>0.
