"""Regression checks for the coupled pressure and moving-feature solver."""
import numpy as np
import pytest
if __package__:
    from . import impact_stationary_joint as joint
    from . import impact_stationary_envelope as env
    from . import test_impact_stationary_envelope as cases
else:
    import impact_stationary_joint as joint
    import impact_stationary_envelope as env
    import test_impact_stationary_envelope as cases


def _flat(x,v,dt,q,axis,vol):
    size=len(x)
    g=np.tile(np.diag([-1.,1.,1.,1.]),(size,1,1))
    r=np.ones(size)
    p=v/np.sqrt(1.-(v*v).sum(axis=1))[:,None]
    start=p.copy()
    def energy():
        return vol@np.sqrt(r*r+(p*p).sum(axis=1))
    h=energy()
    heat=np.zeros(size)
    dx,I,rows,error=joint.sweep(x.copy(),v,dt,q,axis,np.ones(len(q),bool),
        np.zeros(len(q),bool),p,g,np.zeros((size,3,3)),np.zeros_like(v),
        r,vol,heat,axis.copy(),np.zeros(4,np.int64))
    np.testing.assert_allclose(energy(),h,rtol=2.e-13)
    np.testing.assert_allclose(I,(p-start)*vol[:,None],atol=1.e-14)
    np.testing.assert_allclose(I.sum(0),0.,atol=1.e-14)
    np.testing.assert_allclose(np.cross(x,I).sum(0),0.,atol=2.e-14)
    assert (heat>=0.).all() and error<=2.e-13
    assert (rows[:,11]>0.).all()
    return rows,dx,heat


@pytest.mark.parametrize('speed',[.001,.1,.6])
def test_two_faces_share_one_light_node(speed):
    face=np.array([[-1.,-1.,0.],[1.,-1.,0.],[0.,1.,0.]])
    x=np.vstack((face,np.zeros(3),face))
    v=np.zeros_like(x)
    v[:3,2]=speed
    v[4:,2]=-speed
    vol=np.array([.25,.25,.5,.025,.25,.25,.5])
    q=np.array([[0,1,2,3,1],[4,5,6,3,0]],np.int64)
    axes=np.array([[0.,0.,1.],[0.,0.,1.]])
    rows,dx,heat=_flat(x,v,.002,q,axes,vol)
    assert len(rows)==2 and np.all(rows[:,12]==0.) and heat.sum()>0.
    assert abs(v).max()<2.e-13 and abs(dx).max()<1.e-15


@pytest.mark.parametrize('side',[-1.,1.])
def test_actual_approach_on_either_side_of_a_fold(side):
    x=np.array([[-1.,0.,0.],[1.,0.,0.],[0.,-1.,.001],[0.,1.,.001]])
    x[:,2]*=side
    v=np.zeros_like(x)
    v[2:,2]=-.1*side
    q=np.array([[0,1,2,3,2]],np.int64)
    axes=np.array([[0.,0.,1.]])
    rows,dx,heat=_flat(x,v,.02,q,axes,np.ones(4))
    assert len(rows)==1 and rows[0,12]==pytest.approx(.01)
    assert rows[0,10]*side>0. and heat.sum()>0.
    assert np.ptp((x+dx)[:,2])<1.e-14
    v[:2,2]=0.
    v[2:,2]=.1*side
    rows,dx,heat=_flat(x,v,.02,q,axes,np.ones(4))
    assert not rows.size and not heat.any()
    np.testing.assert_array_equal(dx,.02*v)


def test_redundant_and_separating():
    g=np.tile(np.diag([-1.,1.,1.,1.]),(4,1,1))
    D=np.zeros((4,3,3))
    p=np.zeros((4,3))
    p[:,2]=[.1,0.,-.1,.2]
    c=np.kron(np.array([[-1.,1.,0.,0.],[-1.,1.,0.,0.],[0.,-1.,1.,0.],[0.,0.,-1.,1.]]),
              np.array([0.,0.,1.]))
    impulse,w,heat,err=joint._solve(c,p,g,D,np.zeros_like(p),np.ones(4),np.ones(4))
    assert err<2.e-13 and (impulse>=0.).all() and impulse[-1]==heat[-1]==0.
    assert np.min(c@w.ravel())>=-2.e-13 and abs(w[:3]).max()<2.e-13


@pytest.mark.parametrize('side',[-1.,1.])
def test_resolved_incident_side_below_persistence_tolerance(side):
    x=np.array([[-1.,0.,0.],[1.,0.,0.],[0.,-1.,1.1e-14],[0.,1.,1.1e-14]])
    x[:,2]*=side
    q=np.array([[0,1,2,3,2]],np.int64)
    v=np.zeros_like(x)
    axes=np.array([[1.,0.,-.04*side]])
    v[2:,2]=-.03*side
    rows,dx,heat=_flat(x,v,.001,q,axes,np.ones(4))
    assert len(rows)==1 and rows[0,10]*side>0. and heat.sum()>0.
    assert np.ptp((x+dx)[:,2])<1.2e-14


def test_incident_side_survives_restart_but_releases_on_opening():
    import json
    keys=np.array([[19,44,27,92,2]],np.int64)
    local=np.array([[0,1,2,3,2]],np.int64)
    x=np.array([[-.01,0.,0.],[.01,0.,0.],[0.,-.01,1.e-14],[0.,.01,1.e-14]])
    normal=np.array([[0.,0.,1.]])
    axis=-normal
    assert not env.trace._carry(keys,normal,local,x)
    bank=env.trace._carry(keys,normal,local,x,distance=2.e-14)
    restored=env._history(keys,axis,json.loads(json.dumps(bank)))
    np.testing.assert_array_equal(restored,normal)
    x[2:,2]=1.e-10
    assert not env.trace._carry(keys,restored,local,x,distance=2.e-14)


def test_relativistic_contact_networks():
    rng=np.random.default_rng(798701)
    for high in (.03,.35,.85,.98):
        for i in range(120):
            n=int(rng.integers(3,8))
            g=np.tile(np.diag([-1.,1.,1.,1.]),(n,1,1))
            D=np.zeros((n,3,3))
            r=rng.uniform(.7,1.5,n)
            vol=10.**rng.uniform(-1.,.5,n)
            v=rng.normal(size=(n,3))
            v*=rng.uniform(.15*high,high,(n,1))/np.linalg.norm(v,axis=1,keepdims=True)
            p=r[:,None]*v/np.sqrt(1.-(v*v).sum(axis=1))[:,None]
            normals=rng.normal(size=(n-1,3))
            normals/=np.linalg.norm(normals,axis=1,keepdims=True)
            c=np.zeros((n-1,n,3))
            for k in range(n-1):c[k,k:k+2]=[-normals[k],normals[k]]
            c=c.reshape(n-1,-1)
            if i%3==1:c=np.vstack((c,c[0]))
            kick,w,h,e=joint._solve(c,p,g,D,np.zeros_like(p),r,vol)
            assert min(kick)>=-1.e-15 and (h>=0.).all() and e<2.01e-13
            assert min(c@w.ravel())>=-2.01e-13
            dh=vol@((r+h)/np.sqrt(1.-(w*w).sum(axis=1)))-vol@(r/np.sqrt(1.-(v*v).sum(axis=1)))
            assert abs(dh)<1.e-10


def test_two_phases_do_not_share_contact_forces():
    m,state,g,Q,v=cases._flat()
    m.n,m.nz=m.xyz.shape[0],m.xyz.shape[2]
    m.joint=True
    after,checks,_=env.drift(m,.08,state,g,Q,v,m.surface)
    for ck in checks:
        assert len(ck['events'])==1 and ck['gap']>=-5.e-15
        cases._check_budget(ck)
    for a,b in zip(after,(1.,-1.,1.)):np.testing.assert_array_equal(a[0],b*a[1])


def test_gpu_scan_agrees_on_moving_triangles_and_edges():
    from importlib import import_module
    if not import_module("cupy").is_available():pytest.skip("CUDA required")
    rng=np.random.default_rng(9118)
    n=920
    x=rng.normal(size=(n,4,3))
    v=rng.normal(size=x.shape)*.37
    x[:180,:,2]=0.
    x[180:240,3]=x[180:240,:3].mean(1)
    items=np.column_stack((np.arange(4*n).reshape(n,4),np.arange(n)%3)).astype(np.int64)
    h=rng.normal(size=(n,3))
    def run(scan):
        w=np.empty((n,4))
        normal=np.empty((n,3))
        live=np.empty(n,bool)
        closing=np.empty(n)
        hit=scan(x.reshape(-1,3),v.reshape(-1,3),.5,items,h,w,normal,live,closing)
        return hit,live,w[live],normal[live],closing[live]
    a,b=run(joint._scan),run(joint._DeviceScan(items))
    assert a[0]==b[0] and a[0][1]>=0
    for u,w in zip(a[1:],b[1:]):np.testing.assert_array_equal(u,w)
