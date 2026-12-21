"""Independent CPU checks for the local laboratory chart and cold source."""
import numpy as np
import pytest
if __package__:
    from . import impact_geometry as ig, common_space, geometry, impact_material
else:
    import impact_geometry as ig, common_space, geometry, impact_material


def _samples(pair,side):
    # Clock measured relative to contact. Include both lens tips and
    # samples on both sides of that time, all strictly inside one branch.
    t=np.array([-.019,-.008,0.,.005,.009,.018])
    p=pair.a*np.array([.14,.2,.44,.32,.12,.62])
    u=pair.a*np.array([.78,.9,.6,.72,.31,.55])
    X=np.zeros_like(u)
    Y=np.sqrt((pair.R+p)**2-(pair.b/2)**2)*np.array([1,-1,-1,1,1,-1])
    Z=side*(pair.d/2-pair.v*(pair.contact+t)-u/pair.gamma)
    return np.stack((t,X,Y,Z),axis=-1)


def _derivative(fn,x,h):
    # Eighth order, with no dependency on the analytic chart derivatives.
    coeff=np.array([3,-32,168,-672,0,672,-168,32,-3])/(840*h)
    z=x[:,None,None,:]+np.eye(4)[None,:,None,:]*np.arange(-4,5)[None,None,:,None]*h
    return np.einsum('k,njk...->nj...',coeff,fn(z))


def _christoffel(g,dg):
    inv=np.linalg.inv(g)
    q=np.einsum('...ab,...ibj->...aij',inv,dg)
    return .5*(q+q.swapaxes(-2,-1)-np.einsum('...ab,...bij->...aij',inv,dg))


def _einstein(Gamma,dGamma,g):
    R=(np.einsum('...aaij->...ij',dGamma)-np.einsum('...jaai->...ij',dGamma)
       +np.einsum('...aab,...bij->...ij',Gamma,Gamma)
       -np.einsum('...ajb,...bai->...ij',Gamma,Gamma))
    return R-.5*g*np.einsum('...ij,...ij->...',np.linalg.inv(g),R)[...,None,None]


@pytest.mark.parametrize('side',[-1,1])
def test_four_dimensional_geometry_and_source(side):
    pair=common_space.Pair()
    x=_samples(pair,side)
    def fields(z):
        return ig.cold(pair,z[...,0],z[...,1:],side)
    def labels(z):
        return ig.frame(pair,z[...,0],z[...,1:],side)[0]
    def connection(z):
        return _christoffel(*fields(z)[:2])
    g,dg,T=fields(x)
    h=pair.a*.001
    numerical=_derivative(lambda z:fields(z)[0],x,h)
    gamma=connection(x)
    curvature=_einstein(gamma,_derivative(connection,x,h),g)
    print('side, max errors dg, G-T',side,np.max(abs(dg-numerical)),np.max(abs(curvature-T)))
    np.testing.assert_allclose(dg,numerical,rtol=2.e-10,atol=3.e-11)
    np.testing.assert_allclose(T,curvature,rtol=2.e-10,atol=2.e-10)
    assert np.max(abs(T[:,0,3]))>1.
    assert np.all(np.linalg.inv(g)[:,0,0]<0.)
    # Independent pullback of the original collar, using only differences
    # of the three label scalars plus the comoving clock.
    lab,E,inside=ig.frame(pair,x[:,0],x[:,1:],side)
    assert inside.all()
    s,theta,phi=lab.T
    B=pair.a-pair.h*np.cos(s/pair.h)
    rho=pair.R+B*np.cos(theta)
    static,_=geometry.metric(s/pair.h,theta,pair.R/pair.h)
    dlab=_derivative(labels,x,h).swapaxes(-2,-1)
    J=np.zeros_like(g)
    J[:,0,:]=[pair.gamma,0.,0.,side*pair.v*pair.gamma]
    J[:,1:,:]=dlab*np.array([1.,pair.h,pair.R])[None,:,None]
    pulled=J.swapaxes(-2,-1)@np.moveaxis(static,-1,0)@J
    np.testing.assert_allclose(pulled,g,rtol=2.e-10,atol=3.e-11)
    scale=np.stack((np.ones_like(s),B,rho),axis=1)
    np.testing.assert_allclose(E,dlab*scale[:,:,None],rtol=2.e-10,atol=3.e-11)
    Q=np.linalg.inv(E[:,:,1:])
    assert np.all(np.linalg.det(Q)<0.)
    v=-np.einsum('nij,nj->ni',Q,E[:,:,0])
    np.testing.assert_allclose(v,np.broadcast_to([0.,0.,-side*pair.v],v.shape),atol=2.e-15)


def test_flat_face_trace_and_free_boundary():
    pair=common_space.Pair()
    xyz=np.array([[3.,0.,.04],[2.98,0.,.04],[3.12,0.,-.01]])
    g,dg,T=ig.cold(pair,0.,xyz,1)
    np.testing.assert_array_equal(g,np.broadcast_to(ig.ETA,g.shape))
    assert np.all(dg==0.) and np.all(T[1:]==0.)
    assert T[0,0,0]<0.
    # At p=0 the inward radial normal is dX, traction must vanish.
    np.testing.assert_array_equal(T[0,:,1],0.)
    # Approach the p=0 and w=a boundaries from inside the material.
    for face in (True,False):
        d=np.array([1.e-3,1.e-4,1.e-5])
        p=d if face else np.full_like(d,.1)
        u=np.full_like(d,.24) if face else np.sqrt((pair.a-d)**2-p*p)
        xyz=np.column_stack((pair.R+.5*pair.b+p,0.*p,(pair.a-u)/pair.gamma))
        g,dg,T=ig.cold(pair,0.,xyz,1)
        def peaks(t):
            return np.max(abs(t.reshape(len(d),-1)),axis=1)
        assert np.all(peaks(g-ig.ETA)<11*d*d)
        assert np.all(peaks(dg)<20*d)
        if not face:
            assert np.all(peaks(T)<150*d)


def test_fast_path_and_two_elastic_phases():
    pair=common_space.Pair()
    for side in (-1,1):
        x=_samples(pair,side)
        args=pair,x[:,0],x[:,1:],side
        g,dg,T=ig.cold(*args)
        metric,gt,source,vz=ig.reference(*args)
        for full,fast in ((g,metric),(dg[:,0],gt),(T,source)):
            assert fast.flags.c_contiguous
            np.testing.assert_array_equal(full,fast)
        np.testing.assert_allclose(gt,-vz*dg[:,3],atol=1.e-14)
        # Differentiate the two signed actions separately at the cold
        # reference. Their sum must reproduce the geometric source.
        lab,E,inside=ig.frame(*args)
        assert inside.all()
        Q=np.linalg.inv(E[:,:,1:])
        c=np.cos(lab[:,0]/pair.h)
        z=np.cos(lab[:,1])
        B=np.pi/2-c
        j=c/B
        t=c*z/(pair.R/pair.h+B*z)
        coeff=.5*np.column_stack((-j-t,-j+j*t,-t+j*t))
        r=np.hypot(c,np.pi/2*z)
        H=r+4*np.pi*c*z/r
        w=H/(1.+H-c)
        v=np.broadcast_to([0.,0.,vz],(len(g),3))
        deriv=sum(impact_material.evaluate(g,Q,v,w,coeff,phase).dg for phase in (-1,1))
        vol=abs(np.linalg.det(Q))*np.sqrt(-np.linalg.det(g))
        computed=2*(g@deriv@g)/(vol[:,None,None]*pair.h**2)
        print('side, peak two-phase stress difference',side,np.max(abs(computed-T)))
        np.testing.assert_allclose(computed,T,rtol=1.e-11,atol=1.e-11)


def test_two_tips_overlap_only_after_contact():
    pair=common_space.Pair()
    P=.014
    Y=np.sqrt((pair.R+P)**2-.25*pair.b**2)
    xyz=np.array([[0.,Y,0.],[0.,-Y,0.]])
    t=np.array([[-.009],[0.],[.009]])
    g,dg,T=[sum(a) for a in zip(*(ig.cold(pair,t,xyz,s) for s in (-1,1)))]
    g-=ig.ETA
    np.testing.assert_array_equal(g[:2],np.broadcast_to(ig.ETA,g[:2].shape))
    assert np.all(dg[:2]==0.) and np.all(T[:2]==0.)
    assert np.max(abs(g[2]-ig.ETA))>1.e-8 and np.max(abs(T[2]))>0.
    assert np.all(np.linalg.inv(g)[...,0,0]<0.)
    mirror=np.diag([1.,1.,-1.,1.])
    np.testing.assert_allclose(mirror@g[2,0]@mirror,g[2,1],atol=5.e-15)
    np.testing.assert_allclose(mirror@T[2,0]@mirror,T[2,1],atol=5.e-15)
    for s in (-1,1):
        _,_,inside=ig.frame(pair,t,xyz,s)
        np.testing.assert_array_equal(inside,np.broadcast_to(t>0.,inside.shape))
        _,E,corner=ig.frame(pair,0.,[0.,np.sqrt(3.),0.],s)
        assert corner and E.shape==(3,4)
        g,dg,T=ig.cold(pair,0.,[0.,np.sqrt(3.),0.],s)
        np.testing.assert_array_equal(g,ig.ETA)
        assert np.all(dg==0.) and np.all(T==0.)


def test_chart_end_detected():
    pair=common_space.Pair()
    with pytest.raises(ValueError,match='u=0'):
        ig.cold(pair,0.,[3.01,0.,.31/pair.gamma],1)
