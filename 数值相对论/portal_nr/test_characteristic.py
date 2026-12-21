"""CPU sound cones and small CUDA tests against independent material gradients."""
from types import SimpleNamespace

import numpy as np
import pytest

from characteristic import diagnostics, envelope


def test_rest_speeds_and_normal():
    args=(np.eye(3),np.full(3,3.),1.,1.,np.zeros(3),np.array([5.,2.,1.]))
    light,sound=envelope(*args)
    np.testing.assert_allclose([light,sound],[np.sqrt(30.),np.sqrt(15.)])
    for i,h in enumerate(args[-1]):
        a,b=envelope(*args,normal=np.eye(3)[i])
        np.testing.assert_allclose([a,b],[h,h/np.sqrt(2.)])
    with pytest.raises(ValueError):envelope(*args,normal=np.zeros(3))
    with pytest.raises(ValueError):envelope(*args[:3],0.,*args[4:])


def test_moving_grid_contains_boosted_characteristics():
    """Independent reference from Lorentz velocity addition and rest-frame acoustic tensor."""
    count=1024
    rng=np.random.default_rng(121)
    def unit():
        a=rng.normal(size=(count,3))
        return a/np.linalg.norm(a,axis=-1,keepdims=True)
    v=unit()*rng.uniform(0.,.993,(count,1))
    alpha=rng.uniform(.33,2.3,count)
    dil=1./np.sqrt(1.-(v*v).sum(-1))
    s=(alpha/dil)**2
    # F is the map from the material rest frame to orthonormal labels.
    # A=F boost maps spatial increments on the numerical slice into labels.
    F=np.eye(3)+rng.normal(scale=.18,size=(count,3,3))
    F*=rng.uniform(.2,3.,size=(count,3,1))
    B=F@F.transpose(0,2,1)
    A=F@(np.eye(3)+(dil*dil/(dil+1.))[:,None,None]*v[...,None]*v[:,None,:])
    coeff=rng.uniform(2.,4.,(count,3))
    d=rng.uniform(.2,8.,(count,3))
    b=alpha[:,None]*d*np.einsum('nij,nj->ni',A,v)
    normal=unit()
    args=(B,coeff,alpha**2,s,b,d)
    light,fast=envelope(*args)
    _,tight=envelope(*args,exact=True)
    light_n,sound_n=envelope(*args,normal=normal,exact=True)
    assert np.all(light>=fast) and np.all(fast>=tight-1.e-12)
    assert np.all(tight>=sound_n-1.e-12) and np.all(light>=light_n-1.e-12)
    # Test the entire rest-frame bounding sphere at its supporting
    # directions after the boost. The image is an offset ellipsoid.
    Y=F.transpose(0,2,1)@(coeff[...,None]*F)
    top=np.linalg.eigvalsh(Y)[:,-1]+3*np.linalg.det(B)
    fastest=np.sqrt(top/(top+6*np.linalg.det(F)))
    assert np.all(fastest<1.)
    k=np.einsum('ni,nij->nj',normal*d,F)
    for speed,ref in ((fastest,sound_n),(np.ones_like(fastest),light_n)):
        # Label increment per coordinate time for a rest-frame velocity w is
        # alpha F w / (gamma (1+v.w)). Its support solves a scalar quadratic.
        scale=alpha/dil
        a=1.-speed**2*(v*v).sum(-1)
        b=speed**2*scale*abs((k*v).sum(-1))
        c=speed**2*scale**2*(k*k).sum(-1)
        expected=(b+np.sqrt(b*b+a*c))/a
        np.testing.assert_allclose(ref,expected,atol=1.e-12,rtol=2.e-12)
        w=unit()*speed[:,None]
        trial=abs(scale*(k*w).sum(-1)/(1.+(w*v).sum(-1)))
        assert np.all(trial<=ref+1.e-12)


def test_concentration_and_side_information():
    buf=np.zeros((51,2,4,5,6))
    q=SimpleNamespace(info=dict(ale_axes=[[0.,.1,.5,1.],list(range(5))]),rx=None,ry=None)
    buf[48]=.12
    buf[49]=.09
    buf[48,1,2,0,3]=.61
    buf[49,1,2,0,3]=.42
    buf[48,0,1,2,3]=.5
    buf[49,0,1,2,3]=.47
    buf[50]=3+8*6
    values=diagnostics(SimpleNamespace(mesh=q,buf=buf))
    assert values['material_acoustic_courant']==.47
    c=values['material_cfl_detail']
    l,a=c['light'],c['acoustic']
    assert c['nodes']==240 and l['phase']==-1 and a['phase']==1
    assert l['quad']==3 and a['edge_signs']==[-1,1,1]
    assert l['reference_x_y_phi']==[.5,0.,np.pi]
    assert l['node']==[2,0,3] and a['node']==[1,2,3]
    assert l['face_depth']==0 and l['interior_90pct']==0 and a['interior_90pct']==1
    assert a['above_half_by_phase']==[1,1]
    legacy=diagnostics(SimpleNamespace(mesh=q,buf=buf[:49]))
    assert 'material_acoustic_courant' not in legacy
    assert legacy['material_cfl_detail']['light']['peak']==.61


def test_cuda_material_characteristics():
    from solver import Solver, Config, Mesh
    from test_causal_elastic import Action,data
    c=Config(sx=6,sy=8,nz=7,mode=0,amp=0.)
    q=Mesh(c)
    q.info['smart_time']=True
    s=Solver(c,mesh=q,cut=True,causal=True)
    a=Action(q,s.coef.get())
    field,mat=data(a)
    s.U.set(field)
    s.M.set(mat)
    s._matter(0.,report=False)
    s._check('characteristic diagnostic')
    assert s.buf.shape[0]==51
    gpu=s.buf[48:51].get().reshape(3,-1)
    u,v=mat.reshape(6,-1)[:3].T,mat.reshape(6,-1)[3:].T
    g,_,_=a.sample(field,u)
    E=a.edges(u)
    B=a.lagrangian(g,v,E,strain=True)
    coeff=3.+a.sign[:,None]*a.W/(2.*a.w[:,None])
    invg=np.linalg.inv(g)
    clock=np.column_stack([np.ones(len(u)),v])
    sq=-np.einsum('ni,nij,nj->n',clock,g,clock)
    spatial=np.linalg.inv(np.eye(3)+E[a.select].swapaxes(-1,-2))
    beta=-invg[:,1:,0]/invg[:,:1,0]
    d=np.einsum('nqij,nj->nqi',spatial,beta+v)/a.ds
    rates=envelope(B,coeff[:,None],-1./invg[:,0,0,None],sq[:,None],d,
                   1./(a.scale[:,None]*a.ds))
    for i,rate in enumerate(rates):
        np.testing.assert_allclose(gpu[i],q.dt*rate.max(axis=-1),rtol=4.e-13,atol=1.e-14)
        quad=(gpu[2].astype(int)>>(i*3))&7
        # Reverse the octant bit order for the independent CPU reference.
        idx=(quad>>2)+((quad&1)<<2)+(quad&2)
        np.testing.assert_allclose(gpu[i],q.dt*rate[a.idx,idx],rtol=4.e-13,atol=1.e-14)
    assert np.all(gpu[1]<gpu[0])
    detail=diagnostics(s)
    assert detail['material_acoustic_courant']==gpu[1].max()
    # The same frozen fields with a larger dt must still trip the original
    # light check even if the estimated sound CFL is below that threshold.
    scale=.65/np.sqrt(gpu[0].max()*gpu[1].max())
    s.mesh.dt*=scale
    s.dt=s.mesh.dt
    s._matter(0.,report=False)
    assert s.fail.get()[0]==14
