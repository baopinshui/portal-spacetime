"""Two-rate collar tests, including independent synchronous GPU references."""
import numpy as np
import pytest
if __package__:
    from .solver import Config, Mesh, Solver
    from .subcycle import Subcycle, distance, device_bytes
else:
    from solver import Config, Mesh, Solver
    from subcycle import Subcycle, distance, device_bytes


def _mesh(h=.01,padding=20):
    c=Config(sx=12,sy=10,nz=12,dt=h,pad=1.)
    q=Mesh(c)
    def extend(x,dx):
        t=1.1*dx*np.arange(1,padding+1)
        return np.r_[x[0]-t[::-1],x,x[-1]+t]
    q.adapt(extend(q.x,q.dx),extend(q.y,q.dy))
    q.info.update(clock=dict(step=0,tau=0.,nominal=c.dt),smart_time=True)
    return q


def _case(h=.01,checkpoint=None,padding=20):
    q=_mesh(h,padding)
    s=Solver(q.c,checkpoint=checkpoint,mesh=q,causal=True,cut=True,warn_surface=True)
    if checkpoint is None:
        # Put a nonzero signal in the entire overlap and the outer band.
        x,y,z=np.ogrid[:q.nx,:q.ny,:q.c.nz]
        a=np.sin(.7*x+.08*y+2*np.pi*z/q.c.nz)*np.cos(.9*y)
        s.U[4].set(2.e-5*a)
        s.U[14].set(1.e-5*np.roll(a,1,axis=0))
        s.U[7].set(1.e-5*np.roll(a,2,axis=1))
    return s


def test_geometry_and_storage():
    q=_mesh()
    d=distance(q)
    ux,uy=q.info['guard']
    assert d[q.ox-ux:q.ox+q.mx+ux,q.oy-uy:q.oy+q.my+uy].max()==-3
    assert np.max(abs(np.diff(d,axis=0)))==1
    assert np.max(abs(np.diff(d,axis=1)))==1
    assert min(d[0].min(),d[-1].min(),d[:,0].min(),d[:,-1].min())>5
    assert device_bytes(_mesh(padding=16))==0
    assert device_bytes(_mesh(padding=17))>0
    assert np.max(abs(d[2:]-d[:-2]))==np.max(abs(d[:,2:]-d[:,:-2]))==1


def test_both_domains_and_change_dt():
    s=_case()
    d=distance(s.mesh)
    local=Subcycle(s)
    assert local.enabled and local.bytes_device==device_bytes(s.mesh)
    initial=s.snapshot()
    local.stage(check=True)
    nu=s.monitor[1].get()
    speeds=s.buf[48:50].get()
    h=.0075
    local.change_dt(h)
    assert s.dt==s.mesh.dt==h
    np.testing.assert_allclose(s.monitor[1].get(),.75*nu)
    np.testing.assert_allclose(s.buf[48:50].get(),.75*speeds)
    local.evolve(prepared=True)
    assert local.pending and local.span==2*h
    ref=_case(h,initial)
    ref.evolve()
    mid=s.U.get()
    np.testing.assert_allclose(mid[:,d<=3],ref.U.get()[:,d<=3],atol=3.e-14,rtol=0.)
    np.testing.assert_allclose(s.M.get(),ref.M.get(),atol=3.e-14,rtol=0.)
    with pytest.raises(RuntimeError):local.change_dt(h/2)
    local.stage(check=True)
    # Independently prepare the same middle frame to check the full
    # monitor and physical stress without destroying the cached endpoint.
    check=_case(h,s.snapshot())
    check.stage(check=True)
    np.testing.assert_allclose(check.monitor.get(),s.monitor.get(),atol=3.e-14,rtol=0.)
    np.testing.assert_allclose(check.T.get(),s.T.get(),atol=3.e-14,rtol=0.)
    local.evolve(prepared=True)
    assert not local.pending and s.step==2
    ref.evolve()
    big=_case(2*h,initial)
    big.evolve()
    end=s.U.get()
    np.testing.assert_allclose(end[:,d<=0],ref.U.get()[:,d<=0],atol=3.e-14,rtol=0.)
    np.testing.assert_allclose(s.M.get(),ref.M.get(),atol=3.e-14,rtol=0.)
    np.testing.assert_allclose(end[:,d>0],big.U.get()[:,d>0],atol=3.e-14,rtol=0.)
    assert np.max(abs(end[:,d>0]-ref.U.get()[:,d>0]))>1.e-13
    assert np.count_nonzero(s.T.get()[:,d>=-1])==0


def test_midpoint_dense_order():
    errors=[]
    for h in (.02,.01,.005):
        s=_case(h)
        d=distance(s.mesh)
        local=Subcycle(s)
        ref=_case(h,s.snapshot())
        local.evolve()
        assert local.pending
        ref.evolve()
        err=(s.U.get()-ref.U.get())[:,d>3]
        errors.append([np.linalg.norm(err[:10]),np.linalg.norm(err[10:])])
    orders=np.log2(np.array(errors[:-1])/errors[1:])
    print('midpoint local g and dt g orders',orders)
    assert np.min(orders)>3.7


def test_patch_stage_times_and_single_step():
    s=_case()
    times=[]
    def g(t):return 1.e-4*(2*t+t*t+t**3)
    def v(t):return 1.e-4*(2+2*t+3*t*t)
    def boundary(state,t):
        times.append(t)
        state.U[1,0].set(np.full(state.U[1,0].shape,g(t)))
        state.U[11,0].set(np.full(state.U[11,0].shape,v(t)))
    local=Subcycle(s,external=boundary)
    local.evolve()
    h=s.dt
    assert local.pending
    np.testing.assert_allclose(s.U[1,0].get(),g(h),atol=1.e-18)
    np.testing.assert_allclose(s.U[11,0].get(),v(h),atol=1.e-18)
    local.evolve()
    np.testing.assert_allclose(s.U[1,0].get(),g(2*h),atol=1.e-18)
    np.testing.assert_allclose(s.U[11,0].get(),v(2*h),atol=1.e-18)
    local.evolve(pair=False)
    assert not local.pending
    np.testing.assert_allclose(times,[0.,2*h/3,1.5*h,2*h,0.,h/3,.75*h,h])


def test_exterior_courant_controls_pair():
    s=_case()
    local=Subcycle(s)
    local.stage()
    assert local._can_pair()
    local.exterior_rate=.251/s.dt
    assert not local._can_pair()
    local.exterior_rate=0.
    s.monitor[1,0,0,:1].set(np.array([.251]))
    local.evolve(prepared=True)
    assert local.span==s.dt and not local.pending
    local.stage()
    s.monitor[1,s.mesh.ox,s.mesh.oy,:1].set(np.array([.251]))
    local.evolve(prepared=True)
    assert local.span==2*s.dt and local.pending


def test_shift_crosses_rate_interface():
    """A spacelike coordinate line in vacuum must see both halo cells.

    Compare the outer update to one independent step of width 2h and the
    inner update to two synchronized steps of width h. A nonzero periodic
    metric perturbation already fills the overlap in _case.
    """
    h=.002
    s=_case(h)
    q=s.mesh
    d=distance(q)
    i=np.where(d[:,q.ny//2]==0)[0][0]
    x,y=np.ogrid[:q.nx,:q.ny]
    shift=1.16*np.exp(-((x-i)/5.)**8-((y-q.ny//2)/3.)**8)
    shift=np.broadcast_to(shift[...,None],q.shape).copy()
    s.U[0].set(shift**2)
    s.U[1].set(shift)
    assert ((shift>1.) & (d[:,:,None]>0)).any()
    initial=s.snapshot()
    ref=_case(h,initial)
    big=_case(2*h,initial)
    local=Subcycle(s)
    local.evolve()
    assert local.pending
    ref.evolve()
    np.testing.assert_allclose(s.U.get()[:,d<=3],ref.U.get()[:,d<=3],atol=5.e-14,rtol=1.e-13)
    local.evolve()
    ref.evolve()
    big.evolve()
    assert not local.pending
    for keep,reference in [(d<=0,ref),(d>0,big)]:
        np.testing.assert_allclose(s.U.get()[:,keep],reference.U.get()[:,keep],atol=5.e-14,rtol=1.e-13)


def test_edge_normal_needs_both_donors():
    s=_case()
    q=s.mesh
    g=s.U.get()
    g[0,1,q.ny//2]=1.44
    g[1,1,q.ny//2]=1.2
    s.U.set(g)
    s.stage()
    with pytest.raises(FloatingPointError,match='second normal donor'):
        s._check('edge')
