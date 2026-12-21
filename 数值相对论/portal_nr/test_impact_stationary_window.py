"""Adaptive receiver strips, same-slice adjoints and restart."""
import numpy as np
from numpy.testing import assert_array_equal, assert_allclose
from types import SimpleNamespace
if __package__:
    from . import impact_stationary_full as full,impact_stationary_window as window
    from . import impact_stationary_resident as dev, impact_stationary_heat_gpu as hgpu
    from . import impact_stationary_scatter_gpu as scatter, launch_stationary as io
else:
    import impact_stationary_full as full,impact_stationary_window as window
    import impact_stationary_resident as dev, impact_stationary_heat_gpu as hgpu
    import impact_stationary_scatter_gpu as scatter, launch_stationary as io


def test_rectangular_heat_scatter(monkeypatch):
    rng=np.random.default_rng(17)
    shape=(42,22,27)
    h=.0375
    g=SimpleNamespace(size=42,shape=shape,nz=27,origin=np.array([-.7,-.4,0.]),dx=h,
                      rim=SimpleNamespace(h=.2))
    x=rng.uniform([2.,2.,0.],[39.,19.,27.],size=(1731,3))
    y=x+rng.uniform(-.95,.95,size=x.shape)
    x,y=g.origin+h*x,g.origin+h*y
    J=rng.normal(size=x.shape)
    bonds=[(x,y,J)]
    monkeypatch.setenv('PORTAL_NR_V17_BACKEND','reference')
    reference=full.st._heat_path(g,bonds)
    actual=hgpu.stress(g,bonds)
    assert actual is not None and actual.shape==shape+(4,4)
    assert_array_equal(actual,reference)


def test_growth_and_adjoint(tmp_path):
    rng=np.random.default_rng(9874)
    run=full.Full(resolution=8,azimuth=24,joint=True)
    g=run.origin.grid
    cloud=run.particles
    limit=run.coverage['collar_limit']
    # Both mouths, azimuthal wrap and points that already have complete stencils.
    x=np.array([[limit+.002,-.238,g.nz*g.dx*.5],
                [-limit-.035,-.235,g.nz*g.dx-.001],[.186,-.15,0.]])
    a=[rng.normal(size=t.state[0].shape) for t in run.graph.sites]
    cloud.support(x[2:])
    before=cloud.gather(a)
    assert cloud.support(x)
    win=cloud.window
    assert win.pad.tolist()==[8,0] and not cloud.support(x)
    after=cloud.gather(a)
    assert_array_equal(after[win.core][run.graph.active[0]],before[run.graph.active[0]])
    mass=rng.normal(size=(len(x),4,4))
    rho=win.deposit(x,mass)
    assert_allclose(rho.sum((0,1,2)),mass.sum(0),atol=1.e-14)
    assert np.any(rho[win.mask])
    result=cloud.distribute(rho)
    left=g.dx**3*np.sum(rho*after)
    right=sum(run.graph.sites[i].dx**3*np.sum(a[i]*v) for i,v in result.items())
    assert_allclose(left,right,atol=1.e-14,rtol=4.e-14)
    gpu=scatter.distribute(cloud,rho)
    assert gpu.keys()==result.keys()
    for k in gpu:assert_allclose(gpu[k],result[k],rtol=3.e-14,atol=1.e-15)
    # Test the full metric and first derivatives with nonzero perturbations.
    for p,u in zip(run.states,a):p[0][...]=u*.0001
    step=dev.Step(run._atlas(),run.fields,run.states)
    resident=run.sampler(run.states,run.states,step)
    cpu=run.sampler(run.states,run.states)
    for z,b in zip(cpu(.0007,x),resident(.0007,x)):
        assert_allclose(z,b,rtol=2.e-12,atol=2.e-12)
    gpu=dev.deposit(run,x,mass)
    assert_array_equal(rho,gpu.get())
    # Preserve earlier integrated loads across a second independent strip.
    prev=dev.deposit(run,x,mass,subtract=True,fraction=.4)
    y=np.array([[.03,limit+.002,g.dx]])
    cloud.support(y)
    assert win.pad.tolist()==[8,8]
    total=dev.deposit(run,y,mass[:1],subtract=True,fraction=.6,previous=prev)
    reference=.4*window.center(rho,win.shape)+.6*win.deposit(y,mass[:1])-window.center(run.cold,win.shape)
    assert_allclose(total.get(),reference,rtol=1.e-14,atol=1.e-12)
    host=cloud.distribute(total.get())
    gpu=scatter.distribute(cloud,total)
    for k in host:assert_allclose(gpu[k],host[k],rtol=3.e-14,atol=1.e-14)
    io.anchor(run,tmp_path)
    b=io.load(io.save(run,tmp_path))
    assert b.particles.window.manifest()==win.manifest()
    assert not b.particles.support(np.concatenate((x,y)))
    assert_array_equal(b.particles.gather(a),cloud.gather(a))
    for u,v in zip(run.states,b.states):assert_array_equal(u[0],v[0])
