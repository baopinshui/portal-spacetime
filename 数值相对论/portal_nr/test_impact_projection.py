"""Independent invariants of the moving test functions and symmetric bonds."""
import numpy as np
import pytest
if __package__:
    from . import impact_projection as p
else:
    import impact_projection as p


@pytest.mark.parametrize('u',[-.5,-.21,0.,.31,.5])
def test_basis(u):
    w=p.weights(u)
    v=p.derivatives(w,u)
    q=np.arange(-3,4)
    assert w.min()>=0.
    np.testing.assert_allclose(w.sum(axis=1),1.,atol=3.e-16)
    np.testing.assert_allclose(w@q,u,atol=3.e-16)
    np.testing.assert_allclose((w@(q*q))-u*u,.25+np.arange(3)/3.,atol=5.e-16)
    np.testing.assert_allclose(v@q,1.,atol=3.e-16)
    np.testing.assert_allclose(v.sum(axis=1),0.,atol=2.e-16)


def test_metric_variation():
    rng=np.random.default_rng(9)
    grid=rng.normal(size=(10,11,14,4,4))
    grid+=grid.swapaxes(-1,-2)
    x=rng.uniform(3.1,5.9,size=(11,3))
    t=rng.normal(size=(len(x),4,4))
    f=np.zeros_like(grid)
    a=np.zeros(3)
    p.scatter(f,x,1.,a,t)
    v,du=p.gather(grid,x,1.,a)
    np.testing.assert_allclose((f*grid).sum(),(v*t).sum(),atol=2.e-14)
    for j,e in enumerate(np.eye(3)*1.e-5):
        diff=(p.gather(grid,x+e,1.,a)[0]-p.gather(grid,x-e,1.,a)[0])/2.e-5
        np.testing.assert_allclose(diff,du[:,j],atol=4.e-10)


def test_compact_duplex_and_scattered_stress():
    rng=np.random.default_rng(740)
    shape=(11,13,15)
    src=np.zeros((8,3,3)+shape).transpose(0,3,4,5,1,2)
    raw=np.zeros(shape+(3,3))
    grid=rng.uniform(2.51,np.array(shape)-3.51,(40,2,3))
    # Include support all the way to either edge and knots in all axes.
    grid[0]=[[2.5]*3,[7.49,9.49,11.49]]
    grid[1]=[[3.5,4.5,5.5],[4.5,4.5,6.5]]
    for i,(x,y) in enumerate(grid):
        f,g=rng.normal(size=(2,3))
        args=(x,y,f,.82,g,-.35,np.zeros(3),1.)
        p.duplex(raw,*args)
        p.duplex(src[i%8],*args,True)
    a,b=p.finish_bonds(src),p.symmetric(raw)
    np.testing.assert_allclose(a,b,rtol=1.e-13,atol=4.e-15)
    np.testing.assert_array_equal(a,a.swapaxes(-1,-2))
    def div(z):
        return sum(.5*(np.roll(z[...,j],-1,j)-np.roll(z[...,j],1,j)) for j in range(3))
    np.testing.assert_allclose(div(a),div(b),rtol=1.e-13,atol=4.e-15)


@pytest.mark.parametrize('y',[[5.1,5.2,5.7],[6.8,5.9,4.5],[3.5,7.5,3.5]])
def test_local_symmetric_bond_divergence(y):
    # The full directed bond has exactly the same grid divergence as its
    # symmetric correction plus the nodal virial, even across spline knots.
    y=np.array(y)
    x=np.array([5.5,4.2,4.9])
    F=np.array([.2,-.3,.5])
    r=y-x
    origin=np.zeros(3)
    node=np.zeros((13,14,13,4,4))
    P=np.zeros((2,4,4))
    P[0,1:,1:]=np.outer(F,r)
    p.scatter(node,x[None,:],1.,origin,P[:1])
    raw=np.zeros(node.shape[:3]+(3,3))
    p.path(raw,x,y,F,1.,origin,1.)
    sym=p.symmetric(raw)
    np.testing.assert_array_equal(sym,sym.swapaxes(-1,-2))
    np.testing.assert_allclose(sym.sum((0,1,2)),0.,atol=1.e-15)
    S=node[...,1:,1:]+sym
    div=sum(.5*(np.roll(S[...,i],-1,i)-np.roll(S[...,i],1,i)) for i in range(3))
    P[:]=0.
    P[0,0,1:]=F
    P[1,0,1:]=-F
    node[:]=0.
    p.scatter(node,np.stack([x,y]),1.,origin,P)
    np.testing.assert_allclose(div,node[...,0,1:],rtol=1.e-12,atol=1.e-16)
