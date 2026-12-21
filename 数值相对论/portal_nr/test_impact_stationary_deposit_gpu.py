"""Periodic spline deposition on the host and on the device."""
import numpy as np
import pytest
if __package__:
    from . import impact_mesh as mesh,impact_stationary_deposit_gpu as gpu
else:
    import impact_mesh as mesh,impact_stationary_deposit_gpu as gpu


@pytest.mark.parametrize('shape',[(18,21,41),(12,13,4),(11,10,26)])
def test_periodic_stress(shape):
    nx,ny,nz=shape
    rng=np.random.default_rng(43)
    h=.0625
    origin=np.array([-.4,-.31,-2.*h])
    x=rng.uniform([.55,.55,.55],[nx-1.55,ny-1.55,nz+2.45],size=(8290,3))
    x[:6,2]=[.5,1.5,2.5,nz+.5,nz+1.5,nz+2.]
    x=origin+h*x
    s=rng.normal(size=(len(x),4,4))*10.**rng.uniform(-12.,.1,size=(len(x),1,1))
    expected=mesh.periodic_deposit(shape,x,h,origin,s)
    for device in (False,True):
        values=gpu.cp.asarray(s) if device else s
        result=gpu.gpu_deposit(shape,x,h,origin,values,device=device)
        got=result.get() if device else result
        assert got.flags.c_contiguous
        np.testing.assert_array_equal(got.view(np.uint64),expected.view(np.uint64))
    x[0,2]=origin[2]
    with pytest.raises(ArithmeticError,match='donor unavailable'):
        gpu.gpu_deposit(shape,x,h,origin,s,device=True)

