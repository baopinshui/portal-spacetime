"""Short, independent checks of the local impact law."""
import numpy as np
import pytest
from numpy.testing import assert_allclose

if __package__:
    from . import impact_material as mat,impact_inelastic as model,impact_elastic_trace as trace
else:
    import impact_material as mat,impact_inelastic as model,impact_elastic_trace as trace


@pytest.mark.parametrize('speed',[1.e-13,1.e-9,.0003,.1,.8,.99,.99999,.9999999999])
def test_head_on(speed):
    # A symmetric cold, Lorentz-contracted pair stops in this frame.
    # Kinetic energy per point = 6(Gamma-1) + 3 Gamma v^2.
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
    Q=g[:,1:,1:].copy()
    h=np.sqrt(1.-speed*speed)
    Q[:,2,2]=h
    mass=mat.mass_terms(g,Q,np.ones(4),np.zeros((4,3)),np.ones(4))
    v=np.zeros((4,3))
    v[:,2]=[speed,speed,-speed,-speed]
    p=mat.momentum(g,v,*mass)
    a=np.array([-.5,-.5,.5,.5])
    J,w,error,work,heat=model.impulse(p,g,*mass,np.ones(4),a,np.array([0.,0.,1.]))
    assert_allclose(J,24.*speed/h,rtol=1.e-13)
    assert_allclose(w,0.,atol=1.e-13*speed)
    assert_allclose(heat,(6./(1.+h)+3.)*speed**2/h,rtol=1.e-13)
    assert_allclose(work,0.,atol=1.e-13*J*speed)
    assert abs(error)<1.e-13


@pytest.mark.parametrize('sign',[-1.,1.])
@pytest.mark.parametrize('weights',[[-.3,-.7,.41,.59],[-.1,-.35,-.55,1.],[0.,-1.,0.,1.]])
def test_hot_oblique(sign,weights):
    # Independent momentum and Hamiltonian from the full material action,
    # including an old, non-uniform internal energy and nonzero shift.
    weights=np.array(weights)
    n=np.array([.22,-.17,1.])
    n/=np.linalg.norm(n)
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
    g[:,0,2]=g[:,2,0]=np.linspace(-.07,.08,4)
    g[:,1,2]=g[:,2,1]=.14
    g[:,1,1]=1.13
    g[:,0,0]=-np.linspace(.92,1.14,4)
    Q=g[:,1:,1:].copy()
    Q[:,0,2]=.21
    args=np.linspace(.45,1.,4),.18*np.eye(4,3),sign*np.ones(4)
    old=np.array([.7,1.,0.,.19])
    v=np.array([[.16,.2,.74],[0.,-.17,.63],[.03,.04,-.28],[-.21,.08,-.5]])
    V=np.array([.2,.27,.7,.9])
    def state(vel,heat):
        s=mat.evaluate(g,Q,vel,*args,heat=heat)
        return s.p,V*(mat._dot(s.p,vel)-s.L)
    p,H=state(v,old)
    D,B,R=mat.mass_terms(g,Q,*args,heat=old)
    J,w,error,work,heat=model.impulse(sign*p,g,sign*D,sign*B,sign*R,V,weights,n)
    assert J>0. and abs(error)<1.e-13 and abs(weights@w@n)<1.e-13
    assert np.all((heat>0.)==(weights!=0.))
    assert_allclose(V@heat*abs(weights)/2.,V*heat,atol=1.e-14)
    p1,H1=state(w,old+heat)
    assert_allclose(V[:,None]*(p1-p),sign*J*weights[:,None]*n,atol=5.e-13)
    assert_allclose(V@(p1-p),0.,atol=5.e-13)
    assert_allclose(H1-H,sign*work,atol=5.e-13)
    assert_allclose(H1.sum(),H.sum(),rtol=1.e-13)


def test_separating():
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
    mass=mat.mass_terms(g,g[:,1:,1:],np.ones(4),np.zeros((4,3)),np.ones(4))
    a=np.array([-.5,-.5,.5,.5])
    n=np.array([0.,0.,1.])
    p=mat.momentum(g,a[:,None]*n,*mass)
    with pytest.raises(ArithmeticError,match='inactive'):
        model.impulse(p,g,*mass,np.ones(4),a,n)


@pytest.mark.parametrize('kind',[0,1,2])
@pytest.mark.parametrize('u,k',[(.3,.2),(-.3,.2),(.3,0.)])
def test_sustained_sliding(kind,u,k):
    # At t=0 the contact is coplanar and its normal speed vanishes.
    # During a free drift the plane tilts. The signed gap becomes
    # -k*u*t^2 / sqrt(1+(k*t)^2). Test both vertex orderings and edges.
    dt=.5
    axis=np.array([0.,0.,1.])
    if kind==2:
        x=np.array([[-1.,0.,0.],[1.,0.,0.],[0.,-1.,0.],[0.,1.,0.]])
        v=np.zeros_like(x)
        v[:2,2]=-k*x[:2,0]
        v[2:,0]=-u
    else:
        x=np.array([[-1.,-1.,0.],[2.,-1.,0.],[-1.,2.,0.],[0.,0.,0.]])
        v=np.zeros_like(x)
        v[:3,2]=(2.*kind-1.)*k*x[:3,0]
        v[3,0]=u

    def gap(y):
        if kind==2:
            N=np.cross(y[1]-y[0],y[3]-y[2])
            d=y[2]-y[0]
        else:
            N=np.cross(y[1]-y[0],y[2]-y[0])
            d=(1.-2.*kind)*(y[0]-y[3])
        return d@N/np.linalg.norm(N)

    assert_allclose(gap(x+dt*v),-k*u*dt**2/np.sqrt(1.+(k*dt)**2),atol=1.e-15)
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
    Q,w,coeff,sig=g[:,1:,1:].copy(),np.ones(4),np.zeros((4,3)),np.ones(4)
    D,B,R=mat.mass_terms(g,Q,w,coeff,sig)
    V=np.array([.8,.9,1.1,.95])
    earned=np.zeros(4)
    old=mat.evaluate(g,Q,v,w,coeff,sig)
    p,vel=old.p.copy(),v.copy()
    items=np.array([[0,1,2,3,kind]])
    dx,dp,events,error,_=trace._flight(x.copy(),vel,dt,items,axis,p,g,D,B,R,V,earned)
    if u*k<=0.:
        assert len(events)==0
        assert_allclose(dx,dt*v,atol=0.)
        assert_allclose(dp,0.,atol=0.)
        assert_allclose(earned,0.,atol=0.)
        return
    assert len(events) and events[0,12]==0. and np.all(events[:,11]>0.)
    assert earned.sum()>0. and error<1.e-13
    assert gap(x+dx)>=-1.e-13
    assert_allclose(events[0,4:8]@v@axis,0.,atol=1.e-15)
    for j,event in enumerate(events):
        start=event[13:25].reshape(4,3)
        after=event[37:49].reshape(4,3)
        end=events[j+1,12] if j+1<len(events) else dt
        for t in np.linspace(0.,end-event[12],9):
            assert gap(start+t*after)>=-1.e-13
    new=mat.evaluate(g,Q,vel,w,coeff,sig,heat=earned)
    assert_allclose(new.p,p,atol=5.e-13)
    assert_allclose(dp,V[:,None]*(new.p-old.p),atol=5.e-13)
    assert_allclose(dp.sum(0),0.,atol=5.e-13)
    assert_allclose(V@np.cross(x+dx,new.p),V@np.cross(x,old.p),atol=5.e-13,rtol=1.e-13)
    dH=V*((mat._dot(new.p,vel)-new.L)-(mat._dot(old.p,v)-old.L))
    assert_allclose(dH,events[:,49:53].sum(0),atol=5.e-13)
    assert_allclose(dH.sum(),0.,atol=5.e-13)
