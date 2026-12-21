"""Manufactured metric, inter-grid handoff and null paths in two vacuum ends."""
from itertools import product

import numpy as np
import pytest

if __package__:
    from . import adaptive_io,atlas_replay as replay,cartesian,exterior_io
else:
    import adaptive_io,atlas_replay as replay,cartesian,exterior_io


D=18.
T=[0.,.18,.42,.77,1.1]
ETA=np.diag([-1.,1.,1.,1.])


def _nodes(keys,n):
    s,i,j,k=np.array(keys,int).reshape(-1,4).T
    v=((np.arange(n)+.5)*6/n)[None]
    return np.broadcast_arrays(s[:,None,None,None],(6*i[:,None]+v)[:,:,None,None],
                               (6*j[:,None]+v)[:,None,:,None],(6*k[:,None]+v)[:,None,None,:])


def _data(spec,t,kind):
    arrays=[]
    for k,m in [('base',6),('fine',12)]:
        s,x,y,z=(u.ravel() for u in _nodes(spec[k],m))
        a=np.zeros((20,len(s)))
        if kind in ('poly','both'):
            bank=s^((z<0.)&(np.hypot(x,y)<D))
            p=1.e-4*(2.*x-y+3.*z+5.*bank)
            a[1]=p*(1+t+t**3)
            a[11]=p*(1+3*t**2)
        if kind=='refine' and k=='fine':a[3]=.002
        if kind=='redshift':
            a[0]=-2.*t-t**2
            a[10]=-2.-2.*t
        if kind=='shift':
            # Flat spacetime with dZ_inertial = dZ + beta(t) dt.
            beta=1.+(T[2]-t)
            a[0]=beta*beta
            a[3]=beta
            a[10]=-2.*beta
            a[13]=-1.
        d=np.hypot(np.hypot(x,y)-D,z)
        a[:,d<spec['cut']-np.sqrt(3.)]=9.e12
        arrays.append(a)
    return np.concatenate(arrays,axis=1)


def _write(root,kind='flat',raw=True,old=False,legacy=False,transfer=(False,False)):
    x=np.linspace(-10.,10.,21).tolist()
    with adaptive_io.AdaptiveArchive(root,0,4,window=2,raw=raw,tol=1.e-8) as ar:
        for k in (0,2):
            info=dict(model='atlas-test',D=D,material_shape=[3,3,8],
                      origin=[0.,-10.,-10.,0.],spacing=[.3,1.,1.,2*np.pi*D/8],
                      axes_xy=[x,x],clock=dict(step=k,tau=T[k],nominal=.3),smart_time=True,times=T[k:k+3])
            if transfer[k//2]:info['adm_transfer']=True
            if legacy or (old and not k):
                info.update(certified_static_until=1.2,chart_limit=[12.,12.])
            else:
                keys=list(product((0,1),range(-1,6),(-1,0),(-1,0)))
                info['atlas']=dict(n=6,h=1.,cut=4.5,front=21.,base=keys,
                                   fine=[key for key in keys if key[1]==4] if k else [])
            with ar.segment(info,k,2) as part:
                for i in range(k,k+3):
                    a=np.zeros((20,len(x),len(x),8))
                    if kind in ('collar','both'):
                        a[:10]=np.arange(10)[:,None,None,None]*.0002*(1+T[i])
                        a[10:]=np.arange(10)[:,None,None,None]*.0002
                        if kind=='both':
                            a[4]=.42*(1+T[i]**2)
                            a[14]=.84*T[i]
                            a[7]=-.14*T[i]
                            a[17]=-.14
                    if 'atlas' in info:
                        exterior_io.write(part,i,_data(info['atlas'],T[i],kind))
                    part.push(i,a,lambda:dict(metric=a),{})


@pytest.mark.parametrize('raw',[False,True])
def test_polynomial_and_banks(tmp_path,raw):
    _write(tmp_path,'poly',raw)
    with replay.Spacetime(tmp_path) as st:
        for t in (.08,.37,.42,.85,T[-1]):
            for s in (0,1):
                for x,y,z in [(0.,0.,0.),(10.,.2,-.2),(10.,.2,.2),(23.1,.21,.1),(24.8,-.4,.53),
                              (27.1,.32,-.2),(22.6,0.,0.),(22.3,.21,1.51)]:
                    b=s^((z<0) and (np.hypot(x,y)<D))
                    p=2*x-y+3*z+5*b
                    u=1+t+t**3
                    v=1+3*t*t
                    f=st.cartesian_at(t,s,x,y,z)
                    np.testing.assert_allclose(f[:,0,1],np.array([p*u,p*v,2*u,-u,3*u])*1.e-4,
                                               atol=2.e-6 if not raw else 1.e-13,rtol=0.)
                    np.testing.assert_array_equal(f,f.transpose(0,2,1))
        a=st.cartesian_at(.42,1,22.3,.21,1.51)
        a[0]-=ETA
        np.testing.assert_allclose(st.overlap_difference(.42,1,22.3,.21,1.51),a,atol=1.e-13)
        with pytest.raises(ValueError,match='missing block'):
            st.cartesian_at(.25,1,.5,15.,6.)
        np.testing.assert_array_equal(st.cartesian_at(.6,0,65.,0.,0.)[0],ETA)


def test_refined_nodes_and_partials(tmp_path):
    _write(tmp_path,'refine')
    with replay.Spacetime(tmp_path) as st:
        for x in (24.25,24.75,25.25,28.25):
            assert st.cartesian_at(.77,0,x,.25,.25)[0,0,3]==pytest.approx(.002)
        for x in (23.,23.9,24.,24.11,24.9):
            def f(v):return st.cartesian_at(.77,0,v,.25,.25)
            np.testing.assert_allclose((f(x+1.e-5)[0]-f(x-1.e-5)[0])/2.e-5,f(x)[2],atol=1.e-11)


def test_nontrivial_collar_tensor(tmp_path):
    _write(tmp_path,'collar')
    with replay.Spacetime(tmp_path) as st:
        for x,y,z in [(2.9,.48,12.),(-3.,-.41,5.),(1.,3.5,3.),(-2.,-2.5,110.)]:
            s,X,Y,Z,J=cartesian.forward(x,y,z,D)
            q=np.array([.35,X,Y,Z])
            def f(t,a,b,c):return st.cartesian_at(t,int(s),a,b,c)
            fields=f(*q)
            R=np.eye(4)
            R[1:,1:]=J
            np.testing.assert_allclose(R.T@fields[0]@R,st.at(q[0],x,y,z)[0],atol=3.e-14)
            for j,e in enumerate(np.eye(4)*1.e-5):
                np.testing.assert_allclose((f(*(q+e))[0]-f(*(q-e))[0])/2.e-5,fields[j+1],atol=5.e-11)


def test_rays_and_atlas_handoff(tmp_path):
    _write(tmp_path,old=True)
    with replay.Spacetime(tmp_path) as st:
        for s in (0,1):
            for X in (0.,10.,26.):
                ray=st.backtrace(1.1,(X,0.,.5),(0.,0.,1.),sheet=s)
                np.testing.assert_array_equal(ray.sheet,s^((ray.xyz[:,2]<0.)&(X<D)))
                np.testing.assert_allclose(ray.xyz[:,2],ray.tau-.6,atol=3.e-15)
                np.testing.assert_allclose(ray.null,0.,atol=1.e-14)
            sign=1.-2*s
            ray=st.backtrace(1.1,(D+4.55,0.,0.),(1.,0.,0.),sheet=s)
            assert ray.sheet[-1]==-1
            np.testing.assert_allclose(ray.xyz[-1],[sign*3.45,0.,0.],atol=2.e-14)
            np.testing.assert_allclose(ray.p[-1],[-1.,sign,0.,0.],atol=2.e-14)
            ray=st.backtrace(1.1,(sign*3.85,0.,0.),(-sign,0.,0.))
            assert ray.sheet[-1]==s
            np.testing.assert_allclose(ray.xyz[-1],[D+4.95,0.,0.],atol=2.e-14)
            np.testing.assert_allclose(ray.p[-1],[-1.,-1.,0.,0.],atol=2.e-14)


def test_temporal_covector(tmp_path):
    _write(tmp_path,'redshift')
    with replay.Spacetime(tmp_path) as st:
        ray=st.backtrace(1.1,(0.,0.,.2),(0.,0.,1.),sheet=1,substeps=6)
        # ds²=-(1+t)²dt²+dX²+dY²+dZ²; T=t+t²/2 is inertial time.
        np.testing.assert_allclose(ray.xyz[:,2],.2+ray.tau+.5*ray.tau**2-1.1-.605,atol=1.e-13)
        np.testing.assert_allclose(ray.p[:,0],-1.-ray.tau,atol=5.e-14)
        np.testing.assert_allclose(ray.frequency,1.,atol=5.e-14)
        np.testing.assert_allclose(ray.null,0.,atol=1.e-13)


def test_normal_atlas_ray_across_shift_transition(tmp_path):
    _write(tmp_path,'shift')
    with replay.Spacetime(tmp_path) as st:
        xyz,n=(10.,.2,.5),(0.,0.,1.)
        assert st.cartesian_at(T[-1],1,*xyz)[0,0,0]<0.
        assert st.cartesian_at(T[2],1,*xyz)[0,0,0]==pytest.approx(0.,abs=1.e-14)
        assert st.cartesian_at(T[0],1,*xyz)[0,0,0]>0.
        with pytest.raises(ValueError,match='coordinate-stationary'):
            st.backtrace(T[-1],xyz,n,sheet=1)
        ray=st.backtrace(T[-1],xyz,n,sheet=1,observer='normal',frequency=1.75)
        z=xyz[2]+.5*((ray.tau-T[2])**2-(T[-1]-T[2])**2)
        np.testing.assert_allclose(ray.xyz[:,2],z,atol=5.e-14,rtol=0.)
        np.testing.assert_allclose(ray.p[:,0],1.75*(T[2]-ray.tau),atol=5.e-14,rtol=0.)
        np.testing.assert_allclose(ray.frequency,1.75,atol=5.e-14,rtol=0.)
        np.testing.assert_allclose(ray.null,0.,atol=1.e-13)
        assert abs(ray.direction-n).max()<5.e-14


def test_legacy_only(tmp_path):
    _write(tmp_path,legacy=True)
    with replay.Spacetime(tmp_path) as st:
        np.testing.assert_array_equal(st.cartesian_at(.33,1,0.,0.,0.)[0],ETA)
        np.testing.assert_array_equal(st.cartesian_at(.33,1,0.,0.,100.)[0],ETA)
        with pytest.raises(ValueError):st.cartesian_at(.33,1,D+.1,0.,0.)


def test_overlap_product_rule(tmp_path):
    _write(tmp_path,'poly')
    with replay.Spacetime(tmp_path) as st:
        info=st.reader.info_at(1)
        cut=info['atlas']['cut']
        info['clearance']=cut+.8
        t=.18
        h=2.e-6
        def value(x):return st.cartesian_at(t,0,D+x,0.,0.)
        for x in (cut,cut+.4,cut+.8):
            np.testing.assert_allclose(value(x)[2],(value(x+h)[0]-value(x-h)[0])/(2*h),
                                       atol=1.e-9,rtol=1.e-7)
        delta=st.overlap_difference(t,0,D+cut+.4,0.,0.)
        np.testing.assert_allclose(value(cut+.4)[0]-ETA,.5*delta[0],atol=1.e-12)
