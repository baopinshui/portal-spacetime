"""A tangential coordinate solution and an independent outgoing pulse."""
from types import SimpleNamespace as NS
import numpy as np
if __package__:
    from . import impact_stationary_radiation as rad,impact_bridge_exterior as ex
    from . import impact_stationary_solid as solid,impact_stationary_flow as flow
else:
    import impact_stationary_radiation as rad,impact_bridge_exterior as ex
    import impact_stationary_solid as solid,impact_stationary_flow as flow


def test_true_tangential_flow_is_not_radiation():
    r=ex.bg.bridge.Rim(slicing=solid.clock())
    g=ex.bg.Collar(r,n=10,nz=48,guard=14,s=0.)
    f=flow.Frame(g,0.)
    h=.099
    x=np.stack(np.meshgrid(-3.96+h*np.arange(3),h*np.arange(-20,21),
                           h*np.arange(-11,12),indexing='ij'),axis=-1)
    mask=np.zeros(x.shape[:3],bool)
    mask[0,1:-1,1:-1]=True
    i=np.nonzero(mask)
    site=NS(dx=h,edge=i,xyz=x,normal=np.tile([-1.,0.,0.],(len(i[0]),1)))
    G,V,Q,_=f.anchor(3,x)
    a=Q.copy()
    ex.Exterior.radiation(site,G,V,a)
    assert abs(a[0,20,11]-Q[0,20,11]).max()>100.
    rad.response(site,G,V,a)
    np.testing.assert_array_equal(a,Q)


def pulse(n,method):
    # Cartesian normal incidence. Launch to the right, then measure
    # the remaining energy once the complete Gaussian left the grid.
    h=4./(n-1)
    x=np.linspace(-2.,2.,n)
    i=np.array([0,n-1])
    j=np.array([0,0])
    xyz=np.zeros((n,1,1,3))
    xyz[:,0,0,0]=x+8.
    site=NS(dx=h,edge=(i,j,j),xyz=xyz,normal=np.array([[-1.,0.,0.],[1.,0.,0.]]))
    G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(n,1,1,4,4))
    V=np.zeros_like(G)
    A=np.zeros_like(G)
    u=np.exp(-.5*((x-.65)/.15)**2)
    v=(x-.65)/.15**2*u
    nt=int(np.ceil(2.4/(.35*h)))
    dt=2.4/nt
    def rhs(z):
        u,v=z
        V[:,0,0,0,0]=v
        a=A[:,0,0,0,0]
        a[1:-1]=(u[2:]-2*u[1:-1]+u[:-2])/h**2
        if method=='copy':a[i]=a[[1,-2]]
        elif method=='current':ex.Exterior.radiation(site,G,V,A)
        else:rad.response(site,G,V,A)
        return np.stack((v,a))
    def energy(u,v):return h*(np.sum(v*v)+np.sum((np.diff(u)/h)**2))
    z=np.stack((u,v))
    initial=energy(*z)
    for _ in range(nt):
        a=rhs(z)
        b=rhs(z+.5*dt*a)
        c=rhs(z+.5*dt*b)
        d=rhs(z+dt*c)
        z+=dt/6.*(a+2*b+2*c+d)
    return energy(*z)/initial


def test_outgoing_wave_and_convergence():
    assert pulse(81,'copy')>.99
    previous=1.
    for n in (81,161,321):
        live=pulse(n,'new')
        assert abs(live-pulse(n,'current'))<1.e-7
        assert live<.35*previous
        previous=live
    assert previous<.0011


def test_full_box_and_mixed_cones():
    x=np.arange(-2,3)*.24
    xyz=np.stack(np.meshgrid(x,x,x,indexing='ij'),axis=-1)
    mask=np.ones(xyz.shape[:3],bool)
    mask[1:-1,1:-1,1:-1]=False
    n=np.sign(xyz[mask])*(abs(xyz[mask])==x[-1])
    n/=np.linalg.norm(n,axis=1)[:,None]
    site=NS(dx=.24,edge=np.nonzero(mask),xyz=xyz,normal=n)
    K=np.eye(4)
    K[1:,0]=(.13,.24,-.28)
    G=np.broadcast_to(K.T@np.diag([-1.,1.,1.,1.])@K,mask.shape+(4,4))
    V=np.zeros_like(G)
    V[...,0,0]=xyz[...,0]*xyz[...,1]
    a=np.zeros_like(G)
    a[mask]=np.nan
    rad.response(site,G,V,a)
    assert np.isfinite(a).all()
    # Normal +x at y=0 has no radial derivative of the difference.
    # The only term here is transverse advection by -beta_y.
    np.testing.assert_allclose(a[-1,2,2,0,0],.24*.24,atol=1.e-15)
    assert not a[~mask].any()
