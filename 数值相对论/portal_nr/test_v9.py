"""Physical and discrete invariants of v9, independent of the GPU contractions."""
import numpy as np
import pytest
from test_constraint_force import _input, _device, _gauge_lift, _norm
from constraint_force import ConstraintForce, _bounds
from projection_residual import collar
import continuum


@pytest.mark.parametrize('stride',[1,2,3,4])
def test_sampled_diagnostic(stride):
    import constraints
    q,u,t,*_=_input()
    f=dict(q.info,origin=[0.,q.x[0],q.y[0],0.],times=[.18],
           slicing=dict(start=0.,rise=.4,rate=3.))
    reference=constraints.check(u,t,f,stride)
    fast=constraints.check(u,t,f,stride,compiled=True)
    assert fast.keys()==reference.keys()
    for k,v in reference.items():
        if v is None:assert fast[k] is None
        else:assert fast[k]==pytest.approx(v,abs=3.e-12,rel=3.e-13),k


def test_tracefree_control_and_physical_hessian():
    q,u,t,alpha,beta,G,V=_input()
    s=_device(q,u,t)
    dt=.004
    def get(gain,xi):
        s.Gacc.fill(0.)
        f=ConstraintForce(s,gain,shear=True,restore=xi)
        stats=f.measure(s)
        f.apply(s,dt)
        a=s.Gacc.get()/dt
        np.testing.assert_array_equal(s.U.get(),u)
        np.testing.assert_array_equal(s.T.get(),t)
        np.testing.assert_array_equal(a[:10],0.)
        np.testing.assert_allclose(a[10:],_gauge_lift(a[14:],alpha,beta,G),atol=2.e-12)
        # At fixed metric the first variation of both ADM gauge rates
        # is zero, including nonzero shift and g00>0.
        np.testing.assert_allclose(a[10],np.einsum('i..., ...i->...',a[11:14],beta),atol=2.e-12)
        return a,stats
    a,d=get(.30,0.)
    def phi(tau):
        return .5*sum(_norm(collar(u+tau*a,t,q.info)[0],alpha,beta,G,V))
    deriv=(phi(-2*dt)-8*phi(-dt)+8*phi(dt)-phi(2*dt))/(12*dt)
    assert deriv==pytest.approx(-d['force_power'],rel=3.e-11)
    xi=.3
    b,_=get(0.,xi)
    r,_=collar(u,t,q.info)
    H=r[0]-np.einsum('i..., ...i->...',r[1:],beta)
    (i0,i1,rx),(j0,j1,ry)=_bounds(q)
    # All mixed stencils including the periodic seam, arbitrary shifts and
    # nonuniform grid. Compare inside the constant feedback window.
    d1=[np.gradient(H,q.x,axis=0),np.gradient(H,q.y,axis=1),
        (np.roll(H,-1,2)-np.roll(H,1,2))/(2*q.dz)]
    gamma=np.linalg.inv(G)
    for i in range(i0+1,i1-1):
        for j in range(j0+1,j1-1):
            if abs(q.x[i])>min(1.8,.8*rx) or abs(q.y[j])>min(1.8,.8*ry):continue
            hx,hy=np.diff(q.x[i-1:i+2]),np.diff(q.y[j-1:j+2])
            R=np.zeros((q.shape[2],3,3))
            for axis,spacing in enumerate((hx,hy)):
                row=H[i-1:i+2,j] if axis==0 else H[i,j-1:j+2]
                R[:,axis,axis]=2*np.diff(np.diff(row,axis=0)/spacing[:,None],axis=0)[0]/sum(spacing)
            R[:,2,2]=(np.roll(H[i,j],-1)+np.roll(H[i,j],1)-2*H[i,j])/q.dz**2
            R[:,0,1]=R[:,1,0]=np.gradient(d1[1][i-1:i+2,j],q.x[i-1:i+2],axis=0)[1]
            for axis in (0,1):
                v=d1[axis][i,j]
                R[:,axis,2]=R[:,2,axis]=(np.roll(v,-1)-np.roll(v,1))/(2*q.dz)
            tr=np.einsum('ijk,ijk->i',G[i,j],R)
            R-=gamma[i,j]*tr[:,None,None]/3
            inv_h2=[1/np.prod(hx),1/np.prod(hy),1/q.dz**2]
            lap=np.diagonal(G[i,j],axis1=1,axis2=2)@inv_h2
            expected=R*(xi*alpha[i,j]**2/lap)[:,None,None]
            np.testing.assert_allclose(b[14:,i,j].T,expected[:,*np.triu_indices(3)],rtol=3.e-12,atol=2.e-12)
    c,_=get(.30,xi)
    np.testing.assert_allclose(a+b,c,rtol=5.e-13,atol=1.e-12)


def test_v9_no_unforced_motion_and_no_kick():
    import adaptive, slicing, subcycle, control
    from solver import Solver,Config
    c=Config(sx=16,sy=16,nz=12,dt=.005,amp=0.,radius_m=2.,a_m=.3)
    q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True,rim_planes=6,face_batch=4)
    slicing.configure(q,None,(2.,.3))
    q.info['continuous']=continuum.settings(v9=True)
    s=Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)
    L=subcycle.Subcycle(s,adaptive_cfl=True)
    for n in range(16):
        L.stage(check=True)
        d={}
        control.prepare(L,d)
        q.info['times'].append(q.info['times'][-1]+s.dt)
        L.evolve(prepared=True)
    assert np.max(abs(s.U.get()))<2e-12
    assert np.max(abs(s.M.get()))<2e-12
    rng=np.random.default_rng(9)
    u=s.U.get()
    u[10:]=.001*rng.normal(size=u[10:].shape)
    s.U.set(u)
    s.stage(check=True,measure_cfl=True)
    before=(s.U.get(),s.M.get(),s.Macc.get())
    original=s.Gacc.get()
    s.feedback=None
    s.stage(check=True,measure_cfl=True)
    for previous,current in zip(before,(s.U,s.M,s.Macc)):
        np.testing.assert_array_equal(previous,current.get())
    np.testing.assert_array_equal(original[:10],s.Gacc.get()[:10])
    assert np.max(abs(original[10:]-s.Gacc.get()[10:]))>1e-8


def test_v9_restart_guards():
    cfg=continuum.settings(v9=True,filter_strength=.6,restore=.2)
    assert continuum.settings(old=cfg)==cfg
    for args in (dict(restore=1.),dict(filter_strength=-.1),dict(old=cfg,filter_strength=0.)):
        with pytest.raises(ValueError):continuum.settings(v9=True,**args)


def test_synchronized_quality_stop(tmp_path):
    import production
    from adaptive_io import load_checkpoint,ArchiveReader
    c=production.Config(sx=16,sy=16,nz=12,dt=.0056,amp=.008,radius_m=2.,a_m=.3)
    p=production.Policy(epoch=8)
    kw=dict(check_every=1,checkpoint_every=8,window=4,raw=False,tol=1.e-8,warn_surface=True,pipeline=True)
    a,b=tmp_path/'quality',tmp_path/'child'
    out=production.evolve(c,p,a,9,v9=True,rim_planes=0,quality_limit=1.e-12,**kw)
    assert out['stop']=='constraint limit' and out['last'] in (3,4)
    state=load_checkpoint(a)
    assert state[1]['restart_phase']=='synchronized'
    child=production.evolve(c,p,b,2,restart=state,**kw)
    assert child['last']==out['last']+2
    with ArchiveReader([a,b]) as r:
        assert r.last==child['last']
    assert load_checkpoint(b)[1]['quality_count']==2


@pytest.mark.parametrize('pipeline',[False,True])
def test_quality_streak_survives_restart(tmp_path,pipeline):
    import production
    from adaptive_io import load_checkpoint
    c=production.Config(sx=16,sy=16,nz=12,dt=.0056,amp=.008,radius_m=2.,a_m=.3)
    p=production.Policy(epoch=8)
    kw=dict(check_every=1,checkpoint_every=2,window=4,raw=False,tol=1.e-8,
            warn_surface=True,pipeline=pipeline)
    production.evolve(c,p,tmp_path/'a',2,v9=True,rim_planes=0,quality_limit=1.e-12,**kw)
    state=load_checkpoint(tmp_path/'a')
    assert state[1]['quality_limit']==1.e-12 and state[1]['quality_count']==2
    out=production.evolve(c,p,tmp_path/'b',7,restart=state,**kw)
    assert out['stop']=='constraint limit' and out['last'] in (3,4)
    assert load_checkpoint(tmp_path/'b')[1]['restart_phase']=='synchronized'


def test_resume_selects_completed_pair(tmp_path):
    import production,json
    for i,phase in enumerate(('synchronized','dense midpoint')):
        info=dict(continuous=dict(version=2),restart_phase=phase)
        meta=np.frombuffer(json.dumps(dict(info=info)).encode(),np.uint8)
        np.savez(tmp_path/f'checkpoint_{i:012d}.npz',__portal_checkpoint__=meta)
    assert production.restart_path(tmp_path).name=='checkpoint_000000000000.npz'
    with pytest.raises(ValueError,match='synchronized'):
        production.restart_path(tmp_path/'checkpoint_000000000001.npz')
