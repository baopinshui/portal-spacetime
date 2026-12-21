"""Independent finite-difference and stress checks for synchronous collars."""
import numpy as np
import pytest

import adaptive,continuum,slicing,subcycle,geometry
from solver import Solver,Config,cp
from collar_flux import CollarFlux,CollarEvolution
from compatible_flux import match_energy,CollarOperator


def lab():
    c=Config(sx=16,sy=16,nz=12,dt=.005,amp=0.,radius_m=2.,a_m=.3)
    q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True,rim_planes=6,face_batch=4)
    slicing.configure(q,None,(2.,.3))
    q.info['continuous']=continuum.settings(v9=True)
    return Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)


def matrix(x):
    i,j=np.triu_indices(4)
    out=np.empty((*x.shape[1:],4,4))
    out[...,i,j]=out[...,j,i]=np.moveaxis(x,0,-1)
    return out


def test_shared_uniform_cartesian_operator():
    rng=np.random.default_rng(173)
    history=rng.normal(size=(13,9,12,3))
    mdot=rng.normal(size=(13,9,12,4))
    expected=mdot.copy()
    h=.04
    for i in range(3):
        row=np.moveaxis(history[...,i],i,0)
        np.moveaxis(expected[...,0],i,0)[2:-2]-=np.diff(row,n=4,axis=0)/(4.*h*h)
    match_energy(mdot[...,0],history,h)
    np.testing.assert_array_equal(mdot,expected)


def test_graded_operator_matches_composition():
    s=lab()
    q=s.mesh
    I=np.random.default_rng(174).normal(size=(3,*q.shape))
    expected=np.zeros(q.shape)
    for i,x in enumerate((q.x,q.y)):
        a=np.moveaxis(I[i],i,0)
        h=np.diff(x)[:,None,None]
        volume=.5*(h[1:]+h[:-1])
        lap=np.diff(np.diff(a,axis=0)/h,axis=0)/volume
        grad=(a[2:]-a[:-2])/(2*volume)
        cc=(grad[2:]-grad[:-2])/(2*volume[1:-1])
        np.moveaxis(expected,i,0)[2:-2]+=lap[1:-1]-cc
    a=I[2]
    expected+=(np.roll(a,-1,2)-2*a+np.roll(a,1,2))/q.dz**2
    expected-=(np.roll(a,-2,2)-2*a+np.roll(a,2,2))/(4*q.dz**2)
    energy=cp.zeros(q.shape)
    match_energy(energy,cp.asarray(I),None,operator=CollarOperator(q))
    np.testing.assert_allclose(energy.get()[1:-1,1:-1],expected[1:-1,1:-1],atol=2.e-11,rtol=4.e-14)


def test_covariant_conservation_uses_all_connection_terms():
    s=lab()
    q=s.mesh
    f=CollarFlux(s,compatible=False)
    rng=np.random.default_rng(38)
    u=rng.normal(0.,.0001,size=s.U.shape)
    raw=s.restT.get()[...,None]+rng.normal(0.,.02,size=s.T.shape)
    s.U.set(u)
    s.T.set(raw)
    f.stage(s)
    s._check('random conservative RHS')
    delta=matrix(raw-s.restT.get()[...,None])
    table=f.bg.get()
    S0=matrix(table[30:40])[...,None,:,:]
    ref,grad=geometry.metric(q.x[:,None],q.y[None,:],q.D)
    g0=np.moveaxis(ref,(0,1),(-2,-1))[:,:,None]
    d0=np.zeros((*q.shape,4,4,4))
    d0[...,1:3,:,:]=grad.transpose(3,4,0,1,2)[:,:,None]
    du=np.empty_like(d0)
    g=matrix(u[:10])
    du[...,0,:,:]=matrix(u[10:])
    div=np.zeros((*q.shape,4))
    for i,x in enumerate((q.x,q.y)):
        du[...,i+1,:,:]=np.gradient(g,x,axis=i)
        width=np.gradient(x).reshape((-1,1,1,1) if i==0 else (1,-1,1,1))
        v=delta[...,i+1,:]
        div+=(np.roll(v,-1,i)-np.roll(v,1,i))/(2*width)
    du[...,3,:,:]=(np.roll(g,-1,2)-np.roll(g,1,2))/(2*q.dz)
    div+=(np.roll(delta[...,3,:],-1,2)-np.roll(delta[...,3,:],1,2))/(2*q.dz)
    def connection(G,d,S):
        L=.5*(d.swapaxes(-2,-3)+np.moveaxis(d,-3,-1)-d)
        return np.einsum('...ki,...ijl,...jl->...k',np.linalg.inv(G),L,S,optimize=True)
    expected=connection(g0,d0,S0)-connection(g0+g,d0+du,S0+delta)-div
    measured=np.moveaxis(f.rate[:4].get(),0,-1)
    np.testing.assert_allclose(measured[1:-1,1:-1],expected[1:-1,1:-1],atol=4.e-13,rtol=1.e-13)
    np.testing.assert_allclose(np.moveaxis(f.rate[4:].get(),0,-1)[1:-1,1:-1],
                               np.diagonal(delta[...,1:,1:],axis1=-2,axis2=-1)[1:-1,1:-1])
    f.project(s,.001)
    inv=np.linalg.inv(g0+g)
    projected=np.einsum('...i,...ij->...j',inv[...,0,:],matrix(s.T.get()))
    prediction=S0[...,0,:]+delta[...,0,:]+.001*measured
    exact=np.einsum('...i,...ij->...j',prediction,g0+g)/np.sqrt(-np.linalg.det(g0+g))[...,None]
    np.testing.assert_allclose(projected,exact,atol=2.e-13)


@pytest.mark.parametrize('direction_only',[False,True])
def test_cold_stages_and_live_stress(direction_only):
    s=lab()
    stepper=CollarEvolution(subcycle.Subcycle(s,adaptive_cfl=True),conservative=True,
                            direction_only=direction_only)
    for n in range(6):
        stepper.prepare(resume=n==0)
        if n==0:assert not stepper.flux.rate.get().any()
        stepper.advance(.0025)
    assert abs(s.M.get()).max()<1.e-12
    assert abs(s.U.get()).max()<1.e-12
    assert abs(stepper.flux.state.get()).max()<1.e-12
    if direction_only:
        u=s.U.get()
        u+=np.random.default_rng(9).normal(0.,.0001,size=u.shape)
        s.U.set(u)
        s.stage(check=True,measure_cfl=True)
        protected=s.M,s.Macc,s.U,s.Gacc[:10],s.T
        before=[a.get() for a in protected]
        # Both accelerations are dt-scaled. Compare at the same dt, before
        # the independent adaptive controller resizes all stage increments.
        stepper.local.stage(check=True,conserved=stepper.flux)
        stepper.controller.correct()
        for a,old in zip(protected,before):
            np.testing.assert_array_equal(a.get(),old)


def test_flux_startup_uses_only_completed_samples():
    s=lab()
    u=s.U.get()
    u+=np.random.default_rng(90).normal(0.,1.e-5,size=u.shape)
    s.U.set(u)
    stepper=CollarEvolution(subcycle.Subcycle(s,adaptive_cfl=True),startup_only=True)
    for n in range(6):
        s.stage(check=True,measure_cfl=True)
        raw=s.T.get()
        stepper.prepare(resume=n==0)
        np.testing.assert_array_equal(s.T.get(),raw)
        assert (stepper.flux is None)==(n>=3)
        assert stepper.controller.conserved is stepper.flux
        np.testing.assert_array_equal(stepper.controller.knots,s.mesh.info['times'][-4:])
        np.testing.assert_array_equal(stepper.controller.samples[-1].get(),raw)
        stepper.advance(.0025)


def test_default_controller_uses_direct_deposition():
    s=lab()
    stepper=CollarEvolution(subcycle.Subcycle(s,adaptive_cfl=True))
    assert stepper.flux is stepper.controller.conserved is None
    assert stepper.controller.order==3
    with pytest.raises(RuntimeError):stepper.advance(.0025)
    stepper.prepare(resume=True)
    with pytest.raises(RuntimeError):stepper.prepare()
    stepper.advance(.0025)
    stepper.prepare(terminal=True)
    with pytest.raises(RuntimeError):stepper.advance(.0025)
