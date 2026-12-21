"""Host-only ADM transfer and replay checks for v7 and legacy epoch joins."""
import numpy as np
import pytest

if __package__:
    from . import adaptive_io, adm, atlas_replay, cartesian, geometry
    from .test_atlas_replay import _write, T, D
else:
    import adaptive_io, adm, atlas_replay, cartesian, geometry
    from test_atlas_replay import _write, T, D


I,J=np.triu_indices(4)
ETA=np.diag([-1.,1.,1.,1.])[I,J]


def _direct(q):
    """Independent full-matrix ADM definition."""
    g=np.empty((4,4))
    g[I,J]=g[J,I]=q
    L=np.linalg.cholesky(g[1:,1:])
    beta=g[1:,0]
    a2=beta@np.linalg.solve(g[1:,1:],beta)-g[0,0]
    return np.array([.5*np.log(a2),*beta,np.log(L[0,0]),L[1,0],L[2,0],
                     np.log(L[1,1]),L[2,1],np.log(L[2,2])])


def test_transform():
    # Include off-diagonal spatial background and a spacelike coordinate time line.
    rng=np.random.default_rng(84)
    base=geometry.metric(np.linspace(-3.,3.,5),2.2,D)[0][I,J][...,None]
    u=.03*rng.normal(size=(20,5,6))
    u[0]=1.1
    u[1]=1.5
    a=adm.encode(u,base)
    np.testing.assert_allclose(adm.decode(a,base),u,atol=8.e-15)
    for i,j in np.ndindex(5,6):
        b=base[:,i,0]
        g=b+u[:10,i,j]
        v=u[10:,i,j]
        np.testing.assert_allclose(a[:10,i,j],_direct(g)-_direct(b),atol=2.e-15)
        step=2.e-5
        deriv=(_direct(g+step*v)-_direct(g-step*v))/(2.*step)
        np.testing.assert_allclose(a[10:,i,j],deriv,atol=2.e-10)
    tiny=u*1.e-26
    np.testing.assert_allclose(adm.decode(adm.encode(tiny,base),base),tiny,atol=1.e-40)
    for slot in [0,4,7,9]:
        v=np.zeros(10)
        v[slot]=-ETA[slot]
        with pytest.raises(ValueError,match='ADM'):
            adm.encode(v,ETA)
        # exp(-60) is positive, but adding its packed increment to the
        # background gives exactly zero at float64 precision.
        v[slot]=-30.
        with pytest.raises(ValueError,match='ADM'):
            adm.decode(v,ETA)


def test_mixed_derivatives():
    rng=np.random.default_rng(249)
    base=np.zeros((10,3,5,1))
    base[:,0]=geometry.metric(np.linspace(-2.,2.,5),2.,D)[0][I,J][...,None]
    base[4:,1:]=.1*rng.normal(size=base[4:,1:].shape)
    u=.03*rng.normal(size=(2,10,3,5,7))
    a=adm.encode_jets(u,base)
    np.testing.assert_allclose(adm.decode_jets(a,base),u,atol=2.e-15)
    flat=np.zeros((10,3))
    flat[:,0]=ETA
    np.testing.assert_allclose(adm.decode_jets(adm.encode_jets(u,flat),flat),u,atol=2.e-15)
    for j in (1,2):
        def f(h):
            return adm.encode((u[:,:,0]+h*u[:,:,j]).reshape(20,5,7),base[:,0]+h*base[:,j])
        h=1.e-5
        derivative=(f(h)-f(-h))/(2.*h)
        np.testing.assert_allclose(a[:,:,j].reshape(20,5,7),derivative,atol=4.e-11)


def _check_jet(f,q,tol=3.e-9):
    val=f(*q)
    assert np.linalg.eigvalsh(val[0,1:,1:]).min()>0. and np.linalg.det(val[0])<0.
    for j,h in enumerate(np.eye(4)*1.e-5):
        approx=(f(*(q+h))[0]-f(*(q-h))[0])/(2.e-5)
        np.testing.assert_allclose(approx,val[j+1],atol=tol,rtol=1.e-7)


def _hard_archive(path,use_adm):
    x=np.array([-2.,-1.,0.,1.,2.,3.])
    mesh=dict(model='ADM-test',D=D,spacing=[1.,1.,1.,2*np.pi*D/8],
              origin=[0.,-2.,-2.,0.],axes_xy=[x.tolist(),x.tolist()],adm_transfer=use_adm)
    with adaptive_io.AdaptiveArchive(path,0,2,window=2,raw=True) as ar:
        with ar.segment(mesh,0,2) as seg:
            for i in range(3):
                frame=np.zeros((20,6,6,8))
                # Every space/time knot is Lorentzian with alpha=1. Component
                # Hermite gives g00=+1 at t=.5, and g11<0 at x=.5.
                frame[10]=8.*(-1.)**i
                frame[4]=np.where((x==-1.)|(x==2.),15.,0.)[:,None,None]
                frame[6]=.01*np.sin(np.arange(8)*np.pi/4.)
                seg.push(i,frame,lambda:dict(metric=frame),{})


def test_time_and_space_signature(tmp_path):
    path=tmp_path/'old'
    _hard_archive(path,False)
    with adaptive_io.Spacetime(path) as old:
        assert old.at(.5,.5,0.,0.)[0,0,0]>0.
        assert old.at(.5,.5,0.,0.)[0,1,1]<0.
    path=tmp_path/'new'
    _hard_archive(path,True)
    with adaptive_io.Spacetime(path) as st:
        for t in (0.,1.,2.):
            src=st.reader.frame(int(t))
            for x in (-1.,0.,1.,2.):
                f=st.reader.at(t,(x,0.,0.))
                np.testing.assert_allclose(f[:2,I,J].ravel(),src[:,int(x)+2,2,0],atol=4.e-15)
        f=st.at(.5,.5,0.,0.)
        assert f[0,0,0]==pytest.approx(-np.exp(-2.))
        assert f[0,1,1]==pytest.approx(16.**(-1./8.))
        for z in (0.,-1.29,2.*np.pi*D):
            _check_jet(st.at,np.array([.37,.55,.02,z]))


@pytest.mark.parametrize('raw,transfer',[(False,(True,True)),(True,(False,True))])
def test_seams_and_mixed_epochs(tmp_path,raw,transfer):
    _write(tmp_path,'both',raw=raw,transfer=transfer)
    with atlas_replay.Spacetime(tmp_path) as st:
        for i,width in ((0,.8),(2,.6)):
            st.reader.info_at(i)['clearance']=4.5+width
        for t in (.11,.31,.55):
            # The chart handoff is off-knot. Cholesky coordinates must
            # be decoded *before* the tensor is pulled into another basis.
            x,y,z=3.13,.41,5.1
            sheet,X,Y,Z,jac=cartesian.forward(x,y,z,D)
            R=np.eye(4)
            R[1:,1:]=jac
            g=st.cartesian_at(t,int(sheet),X,Y,Z)
            np.testing.assert_allclose(R.T@g[0]@R,st.at(t,x,y,z)[0],atol=3.e-14)
            np.testing.assert_allclose(R.T@g[1]@R,st.at(t,x,y,z)[1],atol=3.e-14)
            def f(t,X,Y,Z):return st.cartesian_at(t,0,X,Y,Z)
            for point in ((X,Y,Z),(D+4.64,.2,.12),(D+7.14,-.33,.12),(10.,.1,-.02)):
                _check_jet(f,np.array([t,*point]),tol=2.e-8)
        # C1 at an epoch change away from mesh nodes.
        for f,point in ((st.at,(.22,-.31,8.1)),
                        (lambda t,*p:st.cartesian_at(t,0,*p),(D+4.8,.2,.13))):
            knot=f(T[2],*point)
            for eps in (-1.e-10,1.e-10):
                np.testing.assert_allclose(f(T[2]+eps,*point),knot,atol=8.e-9)


def test_atlas_shift(tmp_path):
    _write(tmp_path,'shift',transfer=(True,True))
    with atlas_replay.Spacetime(tmp_path) as st:
        ray=st.backtrace(T[-1],(10.,.2,.5),(0.,0.,1.),sheet=1,observer='normal')
        np.testing.assert_allclose(ray.null,0.,atol=5.e-14)
        np.testing.assert_allclose(ray.frequency,1.,atol=5.e-14)


def test_collar_only(tmp_path):
    _write(tmp_path,'both',legacy=True,transfer=(False,True))
    with atlas_replay.Spacetime(tmp_path) as st:
        sheet,X,Y,Z,jac=cartesian.forward(3.1,.54,1.2,D)
        R=np.eye(4)
        R[1:,1:]=jac
        for t in (.23,.54):
            g=st.cartesian_at(t,int(sheet),X,Y,Z)
            np.testing.assert_allclose(R.T@g[0]@R,st.at(t,3.1,.54,1.2)[0],atol=3.e-14)
            np.testing.assert_array_equal(st.cartesian_at(t,1,0.,0.,0.)[0],np.diag([-1.,1.,1.,1.]))
