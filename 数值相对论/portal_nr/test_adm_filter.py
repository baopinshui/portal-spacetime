"""Filter, variational transfer and restarting on a nonuniform grid."""
from types import SimpleNamespace
import numpy as np
import pytest
if __package__:
    from . import adaptive,adm,adm_filter,ale,continuum,rim_momentum,slicing,test_adm_transfer
    from .solver import Config,Solver
else:
    import adaptive,adm,adm_filter,ale,continuum,rim_momentum,slicing,test_adm_transfer
    from solver import Config,Solver


def _matrix(axis,i,f):
    """Independent dense dual-volume adjoint, including packed ends."""
    ids=np.arange(i,len(axis)-i)
    w=np.gradient(axis)[ids]
    h=np.diff(axis[ids])
    B=np.diff(np.eye(len(ids)),axis=0)
    L=-(B.T/h)@B/w[:,None]
    L[[0,-1]]=0.
    s=4./((axis[ids]-axis[ids-1])*(axis[ids+1]-axis[ids]))
    W=np.zeros_like(s)
    W[1:-1]=[f/(s[a]*max(s[a-1:a+2])) for a in range(1,len(s)-1)]
    return np.eye(len(ids))-(L.T*(w*W))@L/w[:,None]


def test_finite_filter():
    x=np.array([-6.,-4.,-3.,-2.5,-2.,-1.,0.,1.,2.,2.5,3.,4.,6.])
    y=np.arange(33.)-16
    ctrl=dict(filter=.91)
    q=SimpleNamespace(info=dict(continuous=ctrl,rim=dict(limits=[1,1])),x=x,y=y,dx=1.,dy=1.)
    fld=np.random.default_rng(98).normal(size=(4,len(x),len(y),2))
    fld[0]=1.
    fld[1]=x[:,None,None]+y[None,:,None]
    fld[2]=(-1.)**y[:,None]
    src=fld.copy()
    adm_filter.apply_cpu(q,fld)
    Fx,Fy=(_matrix(z,1,.91) for z in (x,y))
    ref=src.copy()
    ref[:,1:-1,1:-1]=np.einsum('ai,bj,cijk->cabk',Fx,Fy,src[:,1:-1,1:-1])
    np.testing.assert_allclose(fld,ref,atol=2.e-14,rtol=0.)
    np.testing.assert_allclose(fld[:2],src[:2],atol=2.e-14,rtol=0.)
    np.testing.assert_allclose(fld[2,1:-1,3:-3],.09*src[2,1:-1,3:-3],atol=2.e-15,rtol=0.)
    ctrl['filter']=0.
    adm_filter.apply_cpu(q,fld)
    assert adm_filter.device_bytes(q)==0
    ctrl['filter']=1.01
    with pytest.raises(ValueError):adm_filter.strength(q)


def _solver(wide):
    c=Config(sx=10,sy=12,nz=6,mode=0,dt=.004,amp=0.,a_m=.09)
    q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True,rim_planes=24)
    def refine(axis,labels):
        mid=.5*(labels[1:]+labels[:-1])
        u=np.sort(np.r_[axis,mid[abs(mid)>.5]])
        if wide:u=np.r_[u[0]-.31*np.arange(6,0,-1),u,u[-1]+.31*np.arange(1,7)]
        return u
    q.adapt(refine(q.x,q.rx),refine(q.y,q.ry))
    q.info['adm_transfer']=True
    q.info['ale_axes']=[(a+.02*np.cos(a)).tolist() for a in (q.rx,q.ry)]
    slicing.configure(q,None,(36.,.4))
    q.info['continuous']=continuum.settings(v9=True,filter_strength=.85)
    return Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)


@pytest.mark.parametrize('wide',[False,True])
def test_virtual_work_and_restart(wide,monkeypatch):
    s=_solver(wide)
    q=s.mesh
    i,j=q.info['rim']['limits']
    assert (s.adm_filter.extra is None)==wide
    assert adm_filter.device_bytes(q)==s.adm_filter.coeff.nbytes+(
            0 if wide else s.adm_filter.extra.nbytes)
    s.stage(check=True,measure_cfl=True)
    s._check('filtered equilibrium')
    assert np.max(abs(s.Gacc.get()))<1.e-12
    assert np.max(abs(s.Macc.get()))<1.e-12
    assert s.force_stats['force_ratio']<1.e-12
    # Exercise the independent complex-step and material-force checks
    # with the dense filter inserted into the reference action.
    old=test_adm_transfer.Action.metric
    x,y=slice(i,q.nx-i),slice(j,q.ny-j)
    Fx,Fy=_matrix(q.x,i,.85),_matrix(q.y,j,.85)
    def metric(a,u,field):
        v=adm.encode(field,a.base)
        v[:,x,y]=np.einsum('ai,bj,cijk->cabk',Fx,Fy,v[:,x,y],optimize=True)
        return old(a,u,adm.decode(v,a.base))
    monkeypatch.setattr(test_adm_transfer.Action,'metric',metric)
    monkeypatch.setattr(test_adm_transfer,'solver',lambda ale:s)
    test_adm_transfer.test_action_and_clock(True)
    old_state=s.snapshot()
    converted=ale._adm_source(q,old_state['metric'])[:,x,y]
    packed=s._gather_input().ravel()[:10*s.pack_size].get().reshape(converted.shape)
    np.testing.assert_allclose(converted,packed,atol=3.e-15,rtol=1.e-13)
    donor=rim_momentum.checkpoint(q,q.info,old_state)
    for a,b in zip(donor,rim_momentum.capture(s)):
        np.testing.assert_allclose(a,b,atol=2.e-13,rtol=1.e-13)
    report=rim_momentum.transfer(s,donor)
    assert report['max_scaled_defect']<1.e-11
    np.testing.assert_allclose(s.M.get(),old_state['material'],atol=1.e-12,rtol=0.)
