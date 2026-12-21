"""Nonlinear slice, fixed point, long wavelengths, and synchronized atlas."""
from types import SimpleNamespace
import numpy as np
import pytest
import adaptive,exterior,subcycle,projection
import projection_atlas as pa,projection_fields as pf,projection_elliptic as pe
from geometry import metric
from solver import Config,Solver
from test_v5 import model


def test_elliptic_includes_long_waves():
    n=65
    q=SimpleNamespace(shape=(n,n,12),info={},dz=.55)
    q.x=q.y=np.linspace(-2.,2.,n)
    atlas=pa.ProjectionAtlas(q)
    r=np.zeros((4,*q.shape))
    r[:,n//2,n//2,:]=np.array([1.,-2.,3.,-4.])[:,None]
    diag=np.ones((3,*q.shape))
    u=pe.solve(atlas,q,[r],[diag])[0].reshape(r.shape)
    # A local stencil of six sweeps alone cannot do this.
    assert u[0,n//2,n//2+15,0]>0.
    assert np.max(abs(u[:,~atlas.collar_active]))==0
    np.testing.assert_allclose(u[3],-4*u[0],atol=1.e-15)
    v=pe.solve(atlas,q,[r],[diag],cycles=2)[0].reshape(r.shape)
    def energy(w):
        tmp=np.zeros_like(w)
        pe._sweep(w,tmp,r,diag,pe._weights(q.x),pe._weights(q.y),q.dz,5,True)
        return np.linalg.norm(tmp)
    assert energy(v)<energy(u)<.2*np.linalg.norm(r)


def test_adm_nonzero_shift_and_lie_derivative():
    q=adaptive.build(Config(sx=16,sy=16,nz=12),adaptive.Policy(epoch=6),smart=True)
    atlas=pa.ProjectionAtlas(q)
    patch=pf.Patch(q,atlas,0)
    u=np.zeros((20,q.gn))
    n=np.ravel_multi_index((q.nx//2+1,q.ny//2+1,0),q.shape)
    r=n//q.c.nz
    g,d=metric(q.x[:,None],q.y[None,:],q.D)
    G=g[1:,1:].reshape(3,3,-1)[:,:,r]
    dg=d[:,1:,1:].reshape(2,3,3,-1)[:,:,:,r]
    beta=np.array([1.4,.2,-.11])
    alpha=.9
    u[1:4,n]=G@beta
    u[0,n]=1.+beta@G@beta-alpha**2
    assert u[0,n]>1.
    f=np.zeros((4,q.gn))
    xyz=np.stack(np.broadcast_arrays(q.x[:,None,None],q.y[None,:,None],
                                     np.sin(q.z[None,None,:]/q.D)),axis=0).reshape(3,-1)
    a=np.arange(12).reshape(4,3)/200.
    f[:]=a@xyz+.04
    a[:,2]*=np.sin(q.dz/q.D)/q.dz
    L=np.einsum('i,ijk->jk',f[1:3,n],dg)+a[1:].T@G+G@a[1:]
    dk=L-.25*G*np.trace(np.linalg.solve(G,L))
    tau=.63
    patch.apply(u,f,tau)
    ix=np.triu_indices(3)
    e=np.exp(tau*f[0,n])
    np.testing.assert_allclose(u[4:10,n],(e-1)*G[ix],atol=1.e-14)
    np.testing.assert_allclose(u[1:4,n],e*G@beta,atol=1.e-14)
    assert u[0,n]-1==pytest.approx(e*beta@G@beta-alpha**2)
    v=tau*(e*G*(beta@a[0])-2*alpha*dk)
    np.testing.assert_allclose(u[14:,n],v[ix],atol=1.e-14)


def test_equilibrium_and_both_exteriors():
    q=model()
    s=Solver(q.c,mesh=q,cut=True,causal=True,warn_surface=True)
    ext=exterior.Exterior(s)
    local=subcycle.Subcycle(s,ext)
    pj=projection.Projector(q)
    frame=np.empty(s.U.shape)
    local.stage(check=True)
    s._check('equilibrium')
    original=s.U.get()
    r=pj.project(local,frame,s.dt)
    assert r['status']=='roundoff'
    assert np.array_equal(original,s.U.get())
    local.pending=True
    with pytest.raises(RuntimeError,match='synchronized'):pj.project(local,frame,s.dt)
    local.pending=False

    # Opposite signs distinguish the two sheets. An off-shell packet in
    # vacuum forces both the scalar and vector equations on the AMR grid.
    p=ext.layers[-1]
    u=p.u.get()
    site=p.site.get()
    sheet,xyz=p.l.positions(site)
    delta=np.linalg.norm(xyz-[q.D+8.,0.,2.],axis=1)
    index=[np.flatnonzero(sheet==k)[np.argmin(delta[sheet==k])] for k in (0,1)]
    ids=site[index]
    assert pj.atlas.active[-1][ids].all()
    u[4,ids]=[1.e-4,-2.e-4]
    u[17,ids]=[-1.e-4,2.e-4]
    p.u.set(u)
    ext.exchange()
    local.stage(check=True)
    s._check('perturbed')
    r=pj.project(local,frame,s.dt)
    a,b=r['before']['exterior'],r['after']['exterior']
    assert r['status']=='applied'
    assert b['hamiltonian']<a['hamiltonian'] and b['momentum']<a['momentum']
    assert (abs(p.u.get()[4,ids])<abs(u[4,ids])).all()
    assert ext.snapshot(s,False)[1]['guard_peak']==0.


def test_no_descent_keeps_the_complete_knot(monkeypatch):
    c=Config(sx=16,sy=16,nz=12,amp=.004,dt=.003)
    q=adaptive.build(c,adaptive.Policy(epoch=8),rim_planes=0)
    s=Solver(c,mesh=q,cut=True,causal=True)
    local=subcycle.Subcycle(s)
    local.stage(check=True)
    s._check('initial')
    old=s.U.get()
    mat=s.M.get()
    # Deliberately use the opposite Newton direction.
    solve=pe.solve
    monkeypatch.setattr(pe,'solve',lambda *args:tuple(-v for v in solve(*args)))
    report=projection.Projector(q).project(local,np.empty_like(old),s.dt)
    assert report['status']=='no_descent' and report['trial']['norm']>report['before']['norm']
    assert np.array_equal(old,s.U.get()) and np.array_equal(mat,s.M.get())
    assert s.step==0 and local._prepared


def test_bad_candidate_is_distinct_from_an_invalid_physical_step(monkeypatch):
    c=Config(sx=16,sy=16,nz=12,amp=.004,dt=.003)
    q=adaptive.build(c,adaptive.Policy(epoch=8),rim_planes=0)
    s=Solver(c,mesh=q,cut=True,causal=True)
    local=subcycle.Subcycle(s)
    local.stage(check=True)
    s._check('initial')
    old=s.U.get()
    pj=projection.Projector(q)
    check=s._check
    def fail(where):
        if where=='projected state':
            s.surface_warning={'reason':'candidate only'}
            s.event={'code':9}
            flag=np.zeros(s.fail.shape,s.fail.dtype)
            flag[0]=9
            s.fail.set(flag)
            raise FloatingPointError('candidate signature')
        check(where)
    monkeypatch.setattr(s,'_check',fail)
    report=pj.project(local,np.empty_like(old),s.dt)
    assert report['status']=='invalid_candidate' and report['trial']['code']==9
    assert np.array_equal(old,s.U.get()) and s.event is None and s.surface_warning is None
    assert local._prepared and not np.any(s.fail.get())
    def always_bad(where):
        fail(where)
        raise FloatingPointError('physical state')
    monkeypatch.setattr(s,'_check',always_bad)
    with pytest.raises(FloatingPointError,match='physical state'):
        pj.project(local,np.empty_like(old),s.dt)


def test_only_einstein_defect_is_projected():
    c=Config(sx=16,sy=16,nz=12,amp=.004,dt=.003)
    q=adaptive.build(c,adaptive.Policy(epoch=8),rim_planes=0)
    s=Solver(c,mesh=q,cut=True,causal=True)
    local=subcycle.Subcycle(s)
    pj=projection.Projector(q)
    u=s.U.get()
    u[10,q.nx//2,q.ny//2,1]=.04
    s.U.set(u)
    local.stage(check=True)
    s._check('initial')
    def covariant(frame):
        return pj._residual(0,frame,None,True)[1][:,pj.patches[0].active]
    old=covariant(u)
    assert np.max(np.abs(old))>.01
    report=pj.project(local,np.empty_like(u),s.dt,amount=.6)
    assert report['status']=='applied'
    assert report['gauge_policy']=='preserve_covariant'
    np.testing.assert_allclose(covariant(s.U.get()),old,atol=1.e-13)
    assert report['after']['norm']<report['before']['norm']
