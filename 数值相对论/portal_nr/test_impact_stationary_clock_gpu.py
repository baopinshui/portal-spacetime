"""Device static-frame parity on both collar banks and inertial transition."""
import numpy as np
import pytest
if __package__:
    from . import impact_stationary_clock_gpu as gpu
    from . import impact_stationary_full as full
else:
    import impact_stationary_clock_gpu as gpu
    import impact_stationary_full as full


@pytest.mark.parametrize('nz',[24,168])
def test_fixed_clock_parity(nz):
    if not gpu.cp.is_available():pytest.skip('needs CUDA')
    bg=full.sg.bg
    grid=bg.Collar.__new__(bg.Collar)
    n=8 if nz==24 else 16
    h=.6/n
    c=full.solid.clock(core=.009,shoulder=.129,inner=.43,outer=1.67,ramp=.32)
    grid.rim=bg.bridge.Rim(slicing=c)
    grid.basis=np.diag([1.,1.,1.,2.*np.pi*grid.rim.pair.R/(h*nz)])
    grid.inv=np.linalg.inv(grid.basis)
    frame=full.Frame(grid,0.)
    frame.axial_ramp=.3
    frame.inertial=1.
    frame.single_bank=True
    x=np.random.default_rng(7435).uniform([-.58,-.58,0.],[.58,.58,h*nz],size=(3077,3))
    assert frame._mask(0,0.,x).any()
    ref,deriv=frame.spatial(0,x)
    a,b=gpu.sample(frame,x)
    v=gpu.sample(frame,x,value_only=True)
    for expected,actual in ((ref,a),(deriv,b),(ref,v)):
        np.testing.assert_array_equal(expected,actual)
