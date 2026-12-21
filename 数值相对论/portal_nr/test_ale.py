"""Independent GPU action and CPU remap checks for the moving labels."""
import copy
import numpy as np
import pytest

import ale
from solver import Config,Mesh,Solver


def fixture():
    q=Mesh(Config(sx=20,sy=18,nz=12,amp=0.,dt=.01))
    m=np.zeros((6,2,*q.body))
    g=np.zeros((20,*q.shape))
    x,y,z=np.ix_(q.rx,q.ry,q.z/q.D)
    m[0]=-.3*np.sin(2*x)*(1-.05*np.sin(z))
    m[1]=.012*np.sin(y)*np.cos(z)
    m[3]=.15*np.cos(3*x)
    m[4]=.05*np.sin(z)
    m[5]=.10*np.cos(z)
    m[3:,1]*=-.91
    return q,dict(material=m,metric=g)


def test_cubic_remap():
    x=np.linspace(-1.57,1.57,21)
    y=x+.05*np.sin(2*x)
    y[[0,-1]]=x[[0,-1]]
    f=lambda a:1+3*a-2*a**2+a**3
    np.testing.assert_allclose(ale._interpolate_axis(f(x)[None,:],1,x,y),f(y)[None,:],atol=2.e-14)


def test_labels_and_quadrature():
    q,s=fixture()
    old=ale.coefficients(q)
    previous=s['material'].copy()
    new,report=ale.rezone_state(q,s)
    assert report['accepted'] and report['new']['grid_light_courant']<.9*report['old']['grid_light_courant']
    assert new['metric'] is s['metric']
    np.testing.assert_array_equal(previous,s['material'])
    for a,b in zip(ale.labels(q),(q.rx,q.ry)):
        np.testing.assert_array_equal(a[[0,-1]],b[[0,-1]])
        assert np.all(np.diff(a)>0.)
    updated=ale.coefficients(q)
    for p in range(2,6):
        np.testing.assert_allclose(np.sum(old[p]*old[6]),np.sum(updated[p]*updated[6]),rtol=1.e-12)
    for r in report['projection']:
        assert r['after']<3.e-13
    q.info['ale_axes'][0][3]=q.info['ale_axes'][0][4]
    with pytest.raises(ValueError,match='label axis'):ale.labels(q)


def test_invalid_geometry_is_not_repaired():
    q,s=fixture()
    s['material'][0,0,2]-=2*q.dx
    with pytest.raises(ValueError,match='determinant'):ale.rezone_state(q,s)
    assert 'ale_axes' not in q.info


def test_face_redistribution_preserves_tangent_and_limits_det_change():
    q,s=fixture()
    x,y,z=np.ix_(q.rx,q.ry,q.z/q.D)
    s['material'][0]=-.12*np.sin(2*x)*np.exp(-(y-q.ry[0])/.3)
    s['material'][1]=-.08*np.sin(4*y)
    new,r=ale.rezone_state(q,s)
    assert r['accepted'] and r['fixed_tangents']==['x']
    assert .95<=r['min_det_ratio']<=1.05
    np.testing.assert_array_equal(ale.labels(q)[0],q.rx)
    for j in (0,-1):
        np.testing.assert_array_equal(new['material'][:3,:,:,j],s['material'][:3,:,:,j])
    del q.info['ale_axes']
    s['material'][1]=-.14*np.sin(4*y)
    s['material'][3:]*=3.
    unchanged,r=ale.rezone_state(q,s)
    assert unchanged is s and not r['accepted'] and r['min_det_ratio']>1.05
    assert 'ale_axes' not in q.info
    assert ale._free_tangents(.1,[.1,.2,.25])==(False,True)
    assert ale._free_tangents(.1,[.1,.1,.25])==(True,True)


def test_material_must_remain_in_uniform_guard():
    q,s=fixture()
    q.info['guard']=[3,3]
    s['material'][0]-=3*q.dx
    with pytest.raises(ValueError,match='uniform metric guard'):
        ale.rezone_state(q,s)


def test_gpu_quadrature_and_momenta():
    # On a static background the four canonical charges are the sums of
    # (-T_0i, T_00) with the discrete Lagrangian quadrature and phase sign.
    q,s=fixture()
    target=copy.deepcopy(q)
    new,report=ale.rezone_state(target,s)
    assert report['accepted']
    def check(mesh,state,key):
        mesh.info['smart_time']=True
        gpu=Solver(mesh.c,state,mesh=mesh,cut=True,causal=True,warn_surface=True)
        gpu.stage(check=True)
        gpu._check('ALE test')
        b=gpu.buf.get()
        np.testing.assert_allclose(b[48].max(),report[key]['grid_light_courant'],rtol=2.e-13)
        np.testing.assert_allclose(b[41].min(),report[key]['min_det_map'],rtol=2.e-13)
        charges=b[[31,32,33,30]].sum(axis=(2,3,4)).T
        charges[:,:3]*=-1
        gpu.evolve(prepared=True)
        assert gpu.step==1
        return charges
    before=check(q,s,'old')
    after=check(target,new,'new')
    assert np.max(abs(before-after)/abs(before[:,3:]))<5.e-13


def test_uniform_equilibrium_survives_a_nonuniform_mesh():
    q,s=fixture()
    _,report=ale.rezone_state(q,s)
    assert report['accepted']
    s['material'].fill(0.)
    untouched,report=ale.rezone_state(q,s)
    assert untouched is s and not report['accepted']
    gpu=Solver(q.c,s,mesh=q,cut=True,causal=True)
    gpu.stage(check=True)
    gpu._check('equilibrium')
    assert abs(gpu.Macc.get()).max()<2.e-13
    assert abs(gpu.Gacc.get()).max()<2.e-13
    assert gpu.buf[40].get().max()<1.e-25


def test_metric_pullback_matches_gpu():
    q,s=fixture()
    new,report=ale.rezone_state(q,s)
    assert report['accepted']
    # Includes space-dependent lapse, shift and off-diagonal spatial metric.
    new['metric'][:10]=np.random.default_rng(5).normal(0,.001,(10,*q.shape))
    gpu=Solver(q.c,new,mesh=q,cut=True,causal=True,warn_surface=True)
    gpu.stage(check=True)
    gpu._check('curved ALE')
    b=gpu.buf.get()
    for ph in (0,1):
        cache,metrics=ale._phase(q,new['metric'],new['material'],ale.labels(q),
                                 ale.coefficients(q),ph,(np.zeros(q.mx-1),np.zeros(q.my-1)))
        np.testing.assert_allclose([q.dt*metrics[0],*metrics[1:]],
            [b[48,ph].max(),b[41,ph].min(),b[42,ph].min()],rtol=1.e-13)
        vel=new['material'][3:,ph].reshape(3,-1)
        _,jac,_=ale._charges(vel,cache,np.zeros(4))
        mass=np.linalg.inv(b[21:30,ph].reshape(3,3,-1).transpose(2,0,1))
        np.testing.assert_allclose(mass.sum(axis=0),jac[:3,:3],rtol=2.e-11,atol=1.e-11)
