"""Compare the production clock with an independent orthonormal basis."""
import numpy as np
import pytest
import control, adaptive, slicing, subcycle, geometry
from solver import Config, Solver

def _case():
    c=Config(sx=16,sy=16,nz=12,dt=.0056,amp=0.)
    q=adaptive.build(c,adaptive.Policy(epoch=8),face_batch=4)
    slicing.configure(q,None,(36.,.023))
    q.info['clock']['gravity_cfl']=.32
    s=Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)
    return s,subcycle.Subcycle(s,adaptive_cfl=True)


def _set(s,index,g,v):
    i,j,k=index
    q=s.mesh
    ref=geometry.metric(q.x[i],q.y[j],q.D)[0].reshape(4,4)
    u=s.U.get()
    u[:,i,j,k]=np.r_[(g-ref)[np.triu_indices(4)],v[np.triu_indices(4)]]
    s.U.set(u)


def _norm(g,v):
    alpha=1/np.sqrt(-np.linalg.inv(g)[0,0])
    frame=np.zeros((4,4))
    frame[:,0]=np.r_[1.,-np.linalg.solve(g[1:,1:],g[1:,0])]/alpha
    e,R=np.linalg.eigh(g[1:,1:])
    frame[1:,1:]=R/np.sqrt(e)
    return np.linalg.norm(frame.T@v@frame)


def test_full_frame_rate():
    s,local=_case()
    # This is a vacuum point. The independent eigensystem has no preferred
    # axis, including at a tilted, strongly anisotropic cone.
    site=(2,3,1)
    rng=np.random.default_rng(531)
    for small in (1.,.03,.0003):
        Q=np.linalg.qr(rng.normal(size=(3,3)))[0]
        gamma=Q@np.diag([small,.6,1.1])@Q.T
        b=Q@np.array([.8/np.sqrt(small),.4,.1])
        g=np.empty((4,4))
        g[1:,1:]=gamma
        g[0,1:]=g[1:,0]=gamma@b
        g[0,0]=b@gamma@b-.8**2
        v=rng.normal(size=(4,4))
        v+=v.T.copy()
        _set(s,site,g,v)
        local.stage(check=True)
        s._check('measured')
        assert float(s.monitor[4][site].get())==pytest.approx(_norm(g,v),rel=1.e-10)


def test_spatial_collapse_at_constant_lapse():
    s,local=_case()
    g=np.diag([-1.,.01,1.,1.])
    v=np.diag([0.,-2.,0.,0.])
    _set(s,(2,2,1),g,v)
    local.stage(check=True)
    s._check('measured')
    d={}
    control.prepare(local,d)
    assert d['slice_relative_rate']==0.
    assert d['frame_rate']==pytest.approx(200.)
    assert d['next_dt']==pytest.approx(control.frame_interval(200.,.32))
    assert not local.clock_pair_safe
    assert d['next_gravity_courant']<.32
    assert control.frame_interval(0.,.44)==np.inf
    for invalid in (-1.,np.inf,np.nan):
        with pytest.raises(FloatingPointError):control.frame_interval(invalid,.32)


def test_event_coordinates():
    s,_=_case()
    site=(2,2,1)
    _set(s,site,np.diag([-1.,.0003,1.,1.]),np.zeros((4,4)))
    s.stage(check=True)
    with pytest.raises(FloatingPointError,match='CFL'):s._check('committed')
    assert s.event['node']==list(site)
    assert s.event['courant']>.65 and s.event['dtau']==s.dt

