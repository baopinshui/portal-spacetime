"""Device checks for the experimental constrained acceleration, no archive."""
import adaptive, continuum, control, slicing, subcycle, tangent
from solver import Solver,Config,cp
import numpy as np
import pytest

def _lab():
    c=Config(sx=16,sy=16,nz=12,dt=.005,amp=0.,radius_m=2.,a_m=.3)
    q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True,rim_planes=6,face_batch=4)
    slicing.configure(q,None,(2.,.3))
    q.info['continuous']=continuum.settings(v9=True)
    return Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)

@pytest.mark.parametrize('order,local',[(0,False),(3,False),(3,True)])
def test_no_kick_and_static(order,local):
    s=_lab()
    t=(tangent.Tangent.split(s,local=local) if order==3 else
       tangent.Tangent(s,iters=1,rate=.5,reg=.75,damp=.5))
    q=s.mesh
    L=subcycle.Subcycle(s,adaptive_cfl=True)
    rg,rm=map(cp.zeros_like,(s.Gacc,s.Macc))
    def correct(x):
        protected=s.U,s.M,s.Macc,s.Gacc[:10],s.T
        before=[a.get() for a in protected]
        t.correct(offset=x)
        for a,b in zip(protected,before):np.testing.assert_array_equal(a.get(),b)
    for n in range(12):
        L.stage(check=True)
        control.prepare(L,{},n==0)
        for a,b,c in subcycle.RK:
            if c:s.stage(offset=c*s.dt,check=True)
            correct(c*s.dt)
            for y,k,r in [(s.U,s.Gacc,rg),(s.M,s.Macc,rm)]:
                tangent.axpy(k,r,r,1.,a)
                tangent.axpy(y,r,y,1.,b)
        q.info['times'].append(q.info['times'][-1]+s.dt)
        s.step+=1
    print('static',order,local,abs(s.U.get()).max(),abs(s.M.get()).max())
    assert abs(s.U.get()).max()<2.e-12 and abs(s.M.get()).max()<2.e-12
    u=s.U.get()
    u[10:]=.001*np.random.default_rng(8).normal(size=u[10:].shape)
    s.U.set(u)
    s.stage(check=True,measure_cfl=True)
    rhs=s.Gacc.get()
    correct(0.)
    assert abs(s.Gacc.get()-rhs).max()>1.e-9

def test_schur():
    s=_lab()
    rng=np.random.default_rng(67)
    u=s.U.get()
    u+=.0001*rng.normal(size=u.shape)
    s.U.set(u)
    s.stage(check=True)
    t=tangent.Tangent(s)
    t.dir.set(rng.normal(size=t.dir.shape))
    t.matvec(t.dir,0.)
    x,Ax=[cp.asarray(u.get()) for u in (t.dir,t.ap)]
    for k,c in [(1.,t.c1),(-1.,t.c0)]:
        t.z.U[:]=s.U
        t.lift(t.grid,t.block,(s.U,t.table,t.w,t.z.U,np.float64(k)))
        t.f._residual(t.grid,t.block,(t.z.U,t.table,s.T,c,t.shared,s.fail,np.int32(0)))
    np.testing.assert_allclose((t.c1.get()-t.c0.get())/2,-Ax.get(),atol=3.e-12,rtol=3.e-11)
    t.dir.set(rng.normal(size=t.dir.shape))
    t.matvec(t.dir,0.)
    assert t.inner(x,Ax)>0.
    assert t.inner(x,t.ap)==pytest.approx(t.inner(Ax,t.dir),rel=1.e-11)
