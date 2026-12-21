"""CPU checks of the shared exterior against the independent collar chart.

All grid lengths are in h, laboratory lengths in metres. No solver import,
GPU kernels, initial-data files or time evolution are required.
"""
import numpy as np
import pytest

if __package__:
    from . import cartesian, common_map, common_space, geometry
else:
    import cartesian, common_map, common_space, geometry


@pytest.fixture(scope='module')
def layout():
    return common_space.Layout(common_space.Pair())


def _check(value, reference, tol=5.e-14):
    np.testing.assert_allclose(value, reference, atol=tol, rtol=tol)


@pytest.mark.parametrize('p', [common_space.Pair(),
    common_space.Pair(R=1.6,a=.23,b=3.1,d=3.3,v=.87)])
def test_inward_faces_and_distinct_contact_labels(p):
    # The two lens tips coincide in the laboratory, but are not the same
    # material point carried through the disk identification.
    D=p.R/p.h
    sigma,side=np.meshgrid([-1,1],[1,-1],indexing='ij')
    Y=side*np.sqrt(p.R**2-(.5*p.b)**2)
    azimuth=np.arctan2(Y,-sigma*.5*p.b)
    _check(abs(azimuth[1]-azimuth[0]),2*np.arcsin(p.b/(2*p.R)))
    for face in (-1,1):
        sh,x,y,xi,J=cartesian.forward(sigma*np.pi/2,face*np.pi/2,D*azimuth,D)
        np.testing.assert_array_equal(1-2*sh,sigma)
        _check(xi*p.h,face*sigma*p.a)
        _check(x*p.h,-sigma*p.b/2)
        _check(y*p.h,Y)
        _check(J[...,2,0],face)
        for tau in (0.,.71*p.contact_tau,p.contact_tau):
            lab=p.event(sigma,tau,x,y,xi)
            T=p.gamma*(p.h*tau-face*p.v*p.a)
            _check(lab[...,0],T)
            _check(lab[...,1],0.)
            _check(lab[...,2],Y)
            _check(lab[...,3],sigma*(.5*p.d-p.v*T+face*p.a/p.gamma))
            if face==-1:
                _check(lab[...,1:],p.rim_events(T))
                if tau==p.contact_tau:
                    _check(T,p.contact)
                    _check(lab[0],lab[1])
                    _check(lab[...,3],0.)
                else:
                    assert np.all(lab[...,3]*sigma>0.)
            else:
                assert np.all(lab[...,3]*sigma>0.)


def test_every_disk_bank_and_photon_frequency(layout):
    L=layout
    p=L.pair
    dst,src,A,through=L.halo
    i,j,k=np.unravel_index(dst,L.shape)
    ii,jj,kk=np.unravel_index(src,L.shape)
    assert np.unique(dst).size==np.count_nonzero(~L.physical)*len(L.x)*len(L.y)
    assert np.all(~L.physical[k]) and np.all(L.physical[kk])
    s=np.sign(L.w[k])
    t=np.sign(L.w[kk])
    x=L.x[i]-s*p.B/2
    xi=L.w[k]-s*p.W
    np.testing.assert_array_equal(np.hypot(x,L.y[j])<p.R/p.h,through)
    np.testing.assert_array_equal(t,np.where(through,-s,s))
    _check(L.x[ii]-t*p.B/2,x)
    _check(L.y[jj],L.y[j])
    _check(L.w[kk]-t*p.W,xi)
    # For every ghost, both charts represent the same local point. A is
    # d(source_lab)/d(receiver_lab), a pullback for a wave covector.
    _check(A@p.boost(s),p.boost(t))
    # A donor photon approaching xi=0 from either bank travels along
    # -sign(xi). Inward faces are blueshifted, outward faces redshifted.
    direction=-np.sign(xi)
    k0=-A[:,0,0]+direction*A[:,3,0]
    kz=-A[:,0,3]+direction*A[:,3,3]
    inner=(direction==-s)
    ratio=(1+p.v)/(1-p.v)
    _check(-k0,np.where(through,np.where(inner,ratio,1/ratio),1.))
    _check(kz,-direction*k0)
    assert np.all(k0<0.)
    for sign in (-1,1):
        for side in (inner,~inner):
            selected=(s==sign)&side
            assert np.any(through&selected) and np.any(~through&selected)
    print('halo entries, transmitted, inward/outward frequency factors',
          len(dst),int(through.sum()),ratio,1/ratio)


def test_disk_continuation_in_collar_and_interpolation(layout):
    L=layout
    p=L.pair
    D=p.R/p.h
    # One-sided limits from both sheets must meet in (s,theta,phi).
    # Retaining the same sheet or reversing xi would swap the two faces.
    for face in (-1,1):
        x,y,z,J=cartesian.inverse([0,1],.56*D,.18*D,[face*1.e-8,-face*1.e-8],D)
        _check(x[0],-x[1])
        _check(y[0],y[1])
        _check(z[0],z[1])
        assert np.all(np.sign(y)==face)
        _check(J[0],J[1],1.e-7)

    # At each side of each cut, recover a smooth cubic in local coordinates
    # using actual physical source indices, including translated halo cells.
    sh,x,z=np.meshgrid([0,1],[.48*D,1.48*D],[-.08*L.hw,.08*L.hw],indexing='ij')
    sh,x,z=(v.ravel() for v in (sh,x,z))
    y=np.full_like(x,.15*D)
    start,w=L.stencil(sh,np.column_stack((x,y,z)))
    dst,src,_,through=L.halo
    donor=np.arange(L.N)
    donor[dst]=src
    marked=np.zeros(L.N,bool)
    marked[dst]=through
    def poly(x,y,z):
        return .03*x**3+.07*y**3+z**3+x*y*z-.5*x*z**2+y
    got=np.zeros_like(x)
    visits=np.zeros_like(x)
    for a,b,c in np.ndindex(4,4,4):
        address=start+(a*L.shape[1]+b)*L.shape[2]+c
        visits+=marked[address]
        i,j,k=np.unravel_index(donor[address],L.shape)
        assert np.all(L.physical[k])
        t=np.sign(L.w[k])
        f=poly(L.x[i]-t*p.B/2,L.y[j],L.w[k]-t*p.W)
        got+=f*w[:,0,a]*w[:,1,b]*w[:,2,c]
    np.testing.assert_array_equal(visits,np.where(x<D,32,0))
    _check(got,poly(x,y,z))


def test_null_transit_and_global_time_on_both_faces(layout):
    p=layout.pair
    D=p.R/p.h
    ell=np.pi/2
    tau=np.linspace(0.,2*ell,257)
    # q is the smooth laboratory clock extension in geometric_notes.md.
    # It agrees with the lab clock at the two mouths. The lab coordinates
    # used as virtual flat charts need not agree away from the mouths.
    for s in (-1,1):
        for face in (-1,1):
            speed=-s*face
            xi=speed*(tau-ell)
            sigma=np.where(xi==0.,face,face*np.sign(xi))
            x,y,z,J=cartesian.inverse((1-sigma)/2,.77*D,.26*D,xi,D)
            assert np.all(face*y>ell)
            g,_=geometry.metric(x,y,D)
            v=np.column_stack((np.ones(len(tau)),speed*J[:,:,2]))
            _check(np.einsum('ni,ijn,nj->n',v,g,v),0.)
            q=face*(ell-np.cos(xi))
            T=p.gamma*p.h*(tau-p.v*q)
            endpoints=np.array([0,-1])
            lab=p.event(sigma[endpoints],tau[endpoints],.77*D,.26*D,xi[endpoints])
            _check(T[endpoints],lab[:,0])
            _check(T[-1]-T[0],2*p.gamma*p.a)
            assert np.all(np.diff(T)>=p.h*p.gamma*(1-p.v)*np.diff(tau))
    # Inside the curved rim, check dT against the original material metric.
    x,y=np.meshgrid(np.linspace(-ell,ell,63),np.linspace(-ell,ell,75))
    g,_=geometry.metric(x,y,D)
    dx=np.sin(x)*np.sin(y)
    dy=(ell-np.cos(x))*np.cos(y)
    norm=p.gamma**2*(-1.+p.v**2*(dx**2/g[1,1]+dy**2/g[2,2]))
    assert np.max(norm)<=-1.+2.e-15


def test_collar_affine_overlap_and_bridge_end(layout):
    L=layout
    p=L.pair
    D=p.R/p.h
    sh,xyz=L.anchor()
    x,y,z,J=cartesian.inverse(sh,*xyz.T,D)
    sheet,X,Y,Z,K=cartesian.forward(x,y,z,D)
    np.testing.assert_array_equal(sheet,sh)
    _check(np.column_stack((X,Y,Z)),xyz)
    _check(K@J,np.broadcast_to(np.eye(3),J.shape))
    # Reconstruct the default collar boundary used in Common and Vacuum.join.
    dx=np.pi/16
    def axis(extent):
        n=round(extent/dx)
        return dx*np.arange(-n,n+1)
    x,y=np.meshgrid(axis(4.35),axis(6.10))
    mask=(abs(x)==x.max())|(abs(y)==y.max())
    sh,X,Y,Z,_=cartesian.forward(x[mask],y[mask],0.,D)
    width=p.W-np.max(abs(Z))-2*L.hw
    assert 0.<width<p.v*p.contact_tau
    s=1-2*sh
    for fraction in (0.,.5,.99):
        tau=fraction*width/p.v
        lab=p.event(s,tau,X,Y,Z)
        T_Z,J,H=common_map.jets(s*p.W+Z,tau,p.W,width,p.v)
        _check(p.h*T_Z,lab[:,[0,3]])
        _check(J,p.boost(s)[:,::3,::3])
        _check(H,0.)
        _,J,H=common_map.jets(np.linspace(-width,width,2049),tau,p.W,width,p.v)
        assert np.all(J[:,1,1]>abs(J[:,0,1]))
        assert np.all(np.linalg.det(J)>0.)
        assert np.isfinite(common_space.transform_table(J,H)).all()
    with pytest.raises(ValueError,match='positive width'):
        common_map.jets(L.w,p.contact_tau,p.W,width,p.v)
    print('resolved chart tau upper bound, contact tau',width/p.v,p.contact_tau)


def test_local_normals_of_the_two_rounded_rims():
    p=common_space.Pair()
    D=p.R/p.h
    # P is the radial excess at equal projected laboratory (X,Y) along
    # the bisector X=0. Both P are positive just outside the lens tip.
    P=p.a*np.array([0.,.001,.01,.05,.25,.5,.9])
    Y=np.sqrt((p.R+P)**2-(.5*p.b)**2)
    H=np.sqrt((p.a-P)*(p.a+P))
    T=p.contact
    normals=[]
    heights=[]
    for s in (-1,1):
        phi=np.arctan2(Y,-s*.5*p.b)
        sh,x,y,xi,J=cartesian.forward(s*np.pi/2,-np.arctan2(H,P),D*phi,D)
        tau=(T/p.gamma+s*p.v*xi*p.h)/p.h
        lab=p.event(1-2*sh,tau,x,y,xi)
        _check(lab[:,0],T)
        _check(lab[:,1],0.)
        _check(lab[:,2],Y)
        heights.append(lab[:,3])
        # Tangents at fixed lab T have their axial components contracted.
        tangents=J[:,:,1:].copy()
        tangents[:,2,:]/=p.gamma
        n=np.cross(tangents[:,:,0],tangents[:,:,1])
        n*=np.sign(-s*n[:,2:3])/np.linalg.norm(n,axis=1,keepdims=True)
        _check(np.linalg.norm(n[:,:2],axis=1)/abs(n[:,2]),P/(p.gamma*H))
        normals.append(n)
    excess=heights[1]-heights[0]
    _check(excess,2*P**2/(p.gamma*(p.a+H)))
    _check(normals[0][0]+normals[1][0],0.)
    departure=np.linalg.norm(normals[0]+normals[1],axis=1)
    assert np.all(departure[1:]>0.)
    assert np.all(departure<=2*P/p.a+1.e-14)
    print('at P=0.01a, gap excess (m), one-sided normal tilt (degrees)',
          excess[2],np.degrees(np.arctan(P[2]/(p.gamma*H[2]))))
