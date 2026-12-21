"""Connected vacuum transport with a non-flat exact plane wave.

The first test uses three-dimensional variation inside the tube. The
convergence test has periodic plane fronts, one transverse cell and two
different laboratory ends. No source is applied at an internal interface.
"""
import numpy as np
import pytest
from numpy.testing import assert_allclose
from scipy.integrate import solve_ivp
from types import SimpleNamespace
if __package__:
    from .impact_atlas import Atlas, History, tensor
    from .impact_atlas_grid import Tube
else:
    from impact_atlas import Atlas, History, tensor
    from impact_atlas_grid import Tube


class Sandwich:
    """Exact harmonic vacuum ds²=-F du dV - V F' du² + F² exp(±2χ) dx_i².

    u,V are the two affine null coordinates of the unperturbed tube.
    The Rosen coordinate transform v=F V makes the coordinates harmonic.
    R_uu=-2(F''/F+χ'²) is zero. A nonconstant χ gives Weyl curvature.
    The ODE computes only a reference profile and the two *outer* halos.
    """
    def __init__(self,atlas,direction=1,width=.125,amp=.002):
        self.a,self.d=atlas,direction
        self.width,self.amp=width,amp
        self.x0=-.5*direction
        self.start=-1.06
        self.stop=self.start+1.
        self.start_time=atlas.central(self.start,self.x0)
        def ode(u,y):
            chi,rate=self.chi(u)
            return y[1],-y[0]*rate**2
        sol=solve_ivp(ode,[-width,width],[1.,0.],method='DOP853',
                      rtol=3e-13,atol=1e-15,dense_output=True)
        assert sol.success
        self.profile=sol.sol
        self.after=sol.y[:,-1]

    def chi(self,u):
        r=u/self.width
        q=np.where(abs(r)<1.,1.-r*r,0.)
        return self.amp*q**4,-8.*self.amp*r*q**3/self.width

    def __call__(self,s,xyz):
        z=xyz[...,2]
        t=self.a.central(s,z)-self.start_time
        u=t-self.d*(z-self.x0)
        V=t+self.d*(z-self.x0)
        chi,rate=self.chi(u)
        inside=abs(u)<self.width
        past=u>=self.width
        F=np.ones_like(u)
        dF=np.zeros_like(u)
        if inside.any():
            F[inside],dF[inside]=self.profile(u[inside])
        F[past]=self.after[0]+self.after[1]*(u[past]-self.width)
        dF[past]=self.after[1]
        ddF=-F*rate**2
        assert np.all(F>0.)
        g=np.zeros(z.shape+(4,4))
        v=np.zeros_like(g)
        g[...,0,0]=(1.-F)-V*dF
        g[...,0,3]=g[...,3,0]=self.d*V*dF
        g[...,3,3]=(F-1.)-V*dF
        v[...,0,0]=-2.*dF-V*ddF
        v[...,0,3]=v[...,3,0]=self.d*(dF+V*ddF)
        v[...,3,3]=-V*ddF
        for i,sign in ((1,1),(2,-1)):
            A=np.exp(2.*sign*chi)
            g[...,i,i]=F*F*A-1.
            v[...,i,i]=2.*F*A*(dF+sign*rate*F)
        return g,v


def test_vacuum_domain_and_exchange():
    with pytest.raises(ValueError,match='support'):
        Tube(center=(0.,0.))
    a=Atlas()
    q=Tube(a,nx=3,ny=5,dx=.02,half=18)
    x,y,z=np.moveaxis(q.xyz,-1,0)
    A=np.diag([.1,-.2,.3,.1])
    d=(x*y+z)[...,None,None]*A
    q.initialize(d,-2.*d)
    assert_allclose(tensor(q.state[0],q.L),d,atol=1e-16)
    g,v=q.common(q.s,q.state)
    _,J,_=a.event(q.s,q.xyz)
    expected=tensor(d,J)
    assert_allclose(g[1:-1,1:-1,1:-1],expected,atol=2e-16)
    assert_allclose(v[1:-1,1:-1,1:-1],-2.*expected,atol=3e-16)
    assert np.all(g[:,:,0]==0.) and np.all(g[:,:,-1]==0.)


def test_feed_lab_history_to_owning_segment():
    q=Tube(dx=.02,half=20,nx=2,ny=2,s=-.18)
    a=q.atlas
    A=np.diag([.001,.002,.003,-.001])
    for host in (-1,1):
        mask=q.owner==host
        e,J,_=a.event(q.s,q.xyz[:,:,mask],host)
        origin=e[0,0,:,1:].min(axis=0)-.09
        c=SimpleNamespace(pair=a.pair,origin=origin,mesh=SimpleNamespace(dx=.03))
        X=origin+.03*np.moveaxis(np.indices((8,8,16)),0,-1)
        c.t=a.external(q.s)
        # Dependence on Z ensures that matching only the lab gt fails.
        c.state=((X[...,2]+2.*c.t)[...,None,None]*A,np.broadcast_to(2.*A,X.shape[:-1]+(4,4)))
        q.receive(History(c),host)
        assert_allclose(q.state[0][:,:,mask],(e[...,3]+2.*c.t)[...,None,None]*A,atol=1.e-16)
        assert_allclose(q.state[1][:,:,mask],(2.*J[...,0,0]+J[...,3,0])[...,None,None]*A,atol=1.e-16)
    assert np.all(q.state[:,:,:,q.owner==0]==0.)


def test_stationary_and_3d_nonzero():
    q=Tube(nx=3,ny=3,dx=.02,half=20)
    q.advance(.001)
    assert np.count_nonzero(q.state)==0
    x,y,z=np.moveaxis(q.xyz,-1,0)
    A=np.diag([0.,.001,-.001,0.])
    d=(np.sin(20.*x)*np.cos(55.*y)*(z<-.17))[...,None,None]*A
    q.initialize(d,np.zeros_like(d))
    q.advance(.002)
    assert np.max(abs(q.state[1][:,:,q.owner==0]))>0.


def propagation(dx,direction=1):
    a=Atlas()
    pulse=Sandwich(a,direction)
    q=Tube(a,dx=dx,half=round(.8/dx),s=pulse.start,ends=pulse)
    q.initialize(*pulse(q.s,q.xyz))
    receiver=q.owner==-direction
    assert np.count_nonzero(q.state[:,:,:,receiver])==0
    peak={}
    while q.s<pulse.stop:
        row=q.advance(pulse.stop)
        peak={k:max(v,peak.get(k,0.)) for k,v in row.items()}
    exact,dt=pulse(q.s,q.xyz)
    truth=np.stack((tensor(exact,q.Linv),tensor(dt,q.Linv)))
    # Only compare the receiving lab. It has no incident signal at t=0 or
    # at its external boundary. Waves must pass both chart interfaces.
    measured=q.state[:,:,:,receiver]
    correct=truth[:,:,:,receiver]
    scale=np.max(abs(correct),axis=(1,2,3,4,5))
    err=np.max(abs(correct-measured),axis=(1,2,3,4,5))/scale
    g,dg=q.native_jet()
    assert np.isfinite(g).all() and np.isfinite(dg).all()
    # Compare full physical lab time derivative including grid advection.
    # On receiver the boost maps d/dT to gamma*(d/dτ - v*d* d/dξ).
    radius=dx*.01
    direction4=q.Linv[receiver,:,0]
    def displaced(sign):
        around=q.xyz[:,:,receiver]+sign*radius*direction4[...,1:]
        s=a.from_central(a.central(q.s,q.xyz[:,:,receiver,2])+
                         sign*radius*direction4[...,0],around[...,2])
        return tensor(pulse(s,around)[0],q.Linv[receiver])
    derivative=(displaced(1)-displaced(-1))/(2.*radius)
    lab=np.max(abs(dg[:,:,receiver,0]-derivative))/np.max(abs(derivative))
    result=dict(dx=dx,steps=q.steps,direction=direction,metric=float(err[0]),
                velocity=float(err[1]),lab_time=float(lab),**peak)
    print('vacuum atlas',result)
    return result


def test_plane_wave_converges():
    low=propagation(.01)
    high=propagation(.005,-1)
    for key in ('metric','velocity','lab_time'):
        assert high[key]<.65*low[key]
    assert high['metric']<.12


if __name__=='__main__':
    import sys
    propagation(float(sys.argv[1]))
