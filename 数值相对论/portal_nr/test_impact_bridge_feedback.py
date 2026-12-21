"""Characteristic transfer at real, simultaneous events, including corners."""
import numpy as np
import pytest
from types import SimpleNamespace
if __package__:
    from . import impact_bridge_feedback as fb,impact_bridge_feedback_audit as audit
    from .test_impact_bridge_volume import incoming
else:
    import impact_bridge_feedback as fb,impact_bridge_feedback_audit as audit
    from test_impact_bridge_volume import incoming

cs=audit.cs
ETA=np.diag([-1.,1.,1.,1.])


def test_incoming_and_outgoing_plane():
    shape=(8,7,6)
    h=.125
    b=fb.Boundary(shape,h)
    g=np.broadcast_to(ETA,shape+(4,4))
    u=np.zeros_like(g)
    v=np.zeros_like(g)
    x=h*np.arange(shape[0])
    u[...,1,1]=x[:,None,None]
    v[...,1,1]=-1.
    parent=np.zeros((len(b.ids),4,4,4))
    right=b.side[0]==1
    middle=right & (b.side[1]==0) & (b.side[2]==0)
    # Free outgoing wave from the child and no incoming exterior wave.
    a,_=b.rhs(u,v,g,parent)
    assert not a[middle].any()
    # An outgoing plane present in the parent cannot drive a second copy.
    parent[:,0,1,1]=-1.
    parent[:,1,1,1]=1.
    u[:]=0.
    v[:]=0.
    a,_=b.rhs(u,v,g,parent)
    assert not a[middle].any()
    # Reverse the gradient. A wave now enters on the upper x boundary.
    parent[:,1,1,1]=-1.
    a,_=b.rhs(u,v,g,parent)
    np.testing.assert_array_equal(a[middle,1,1],-4./h)


def test_lapse_shift_and_corner_terms():
    shape=(9,8,7)
    h=.125
    b=fb.Boundary(shape,h)
    beta=np.array([.15,-.08,.21])
    lapse=.87
    g=np.broadcast_to(ETA,shape+(4,4)).copy()
    g[...,0,0]=beta@beta-lapse*lapse
    g[...,0,1:]=g[...,1:,0]=beta
    A=lapse**2*np.eye(3)-np.outer(beta,beta)
    H=np.array([[2.,.15,.3],[.15,-.4,.03],[.3,.03,.2]])
    w=np.array([-.75,.24,.03])
    xyz=np.indices(shape).transpose(1,2,3,0)*h
    u=np.zeros_like(g)
    v=np.zeros_like(g)
    u[...,2,2]=.5*np.einsum('...i,ij,...j->...',xyz,H,xyz)
    v[...,2,2]=xyz@w
    parent=np.zeros((len(b.ids),4,4,4))
    parent[:,0]=v[b.edge]
    parent[:,1:,2,2]=xyz[b.edge]@H
    a,_=b.rhs(u,v,g,parent)
    expected=np.sum(A*H)+2.*beta@w
    np.testing.assert_allclose(a[:,2,2],expected,atol=1.e-12,rtol=0.)


def test_moving_lab_tensor_jet():
    g,c=incoming()
    b=fb.Boundary(c.xyz.shape[:3],c.mesh.dx)
    x=c.xyz[b.edge][::31]
    r=g.rim
    rng=np.random.default_rng(51)
    for f in g.state[:2]:
        f[:]=1.e-9*rng.normal(size=f.shape)
        f+=f.swapaxes(-1,-2)
    u,d,count=fb.sample(g,c,x)
    assert count['collar']==len(x)
    for host in (-1,1):
        j=(np.where(x[:,2]>=0.,1,-1)==host)
        E=np.column_stack((np.full(int(j.sum()),r.atlas.clock(g.s)),x[j]))
        s,X,J,K=g.rim.inverse(E,host)
        y,v=fb.at.pullback(*g.sample(X,full=False),J,K)
        np.testing.assert_allclose(u[j],y,atol=2.e-22,rtol=1.e-13)
        np.testing.assert_allclose(d[j],v,atol=2.e-21,rtol=1.e-13)
    # Moving donor, fixed receiver. Basis rates cannot be omitted.
    eps=1.e-6
    base=g.s
    data=g.state[0].copy()
    def displaced(t):
        g.s=base+t
        g.state[0][:]=data+t*g.state[1]
        return fb.sample(g,c,x)[0]
    fd=(displaced(eps)-displaced(-eps))/(2.*eps*c.pair.gamma)
    np.testing.assert_allclose(fd,d[:,0],rtol=1.e-7,atol=5.e-15)


def test_subcycles_are_audited_without_touching_endpoints():
    g,c=incoming(True)
    g=cs.bg.Collar(g.rim,n=8,nz=12,guard=12,s=g.s)
    d=cs.central.Disk(g,layers=7)
    dt=1.e-6
    b=fb.Boundary(c.xyz.shape[:3],c.mesh.dx)
    old=[k.copy() for k in (*c.state,c.face)]
    slope=2.e-7
    d.state[1][...,1,1]=d.active*slope
    f=fb.Interval(g,[c],dt,disk=d)
    s=g.s
    g.s=d.s=s+dt/2.
    d.state[0][...,1,1]=d.active*(dt/2.*slope)
    c.flow=(None,)
    f.midpoint()
    assert c.flow is None and c.feedback is not None and not c.feedback.cold
    acc=np.zeros_like(c.state[0])
    c.feedback.apply(c,c.t+.75*dt,*c.state[:2],c.metric()[0],acc)
    assert not acc[~b.edge].any() and acc[b.edge].any()
    f.close()
    assert c.feedback is None and c.flow is None
    g.s=d.s=c.t=s+dt
    d.state[0][...,1,1]=d.active*(dt*slope)
    r=f.audit()[0]
    assert r['calls']==r['predicted_calls']==1
    assert r['incident']>0. and r['prediction_metric_error']<1.e-26
    for x,y in zip(old,(*c.state,c.face)):np.testing.assert_array_equal(x,y)


def test_outgoing_packet_reflection():
    low,mid,high=[audit.pulse(n)['peak'] for n in (128,256,512)]
    assert .8<audit.pulse(256,absorbing=False)['peak']<1.1
    assert high<.00035 and low>3.*mid>9.*high


def test_live_one_sided_hermite_never_reads_excisions():
    n=13
    g=SimpleNamespace(dx=.125,origin=np.zeros(3))
    X=g.dx*np.indices((n,n,n)).transpose(1,2,3,0)
    x,y,z=np.moveaxis(X,-1,0)
    u=np.zeros(X.shape[:3]+(4,4))
    v=np.zeros_like(u)
    u[...,1,1]=x*x+2.*x*y+z*z
    v[...,1,1]=3.*z-y
    g.state=u,v
    live=(x>=4*g.dx)&(y+z>4*g.dx)
    u[~live]=v[~live]=np.nan
    graph=SimpleNamespace(sites=(None,g),active=(None,live))
    # Same derivative at a shared plane, including a face whose left
    # support is entirely inactive. check from both sides of x=5h.
    coords=g.dx*np.array([[4.1,4.35,4.75],[5.-1.e-6,4.,4.1],[5.+1.e-6,4.,4.1]])
    a,b,c=coords.T
    U,D=fb._read(g,coords,False,graph)
    assert np.isfinite(U).all() and np.isfinite(D).all()
    np.testing.assert_allclose(U[:,1,1],a*a+2.*a*b+c*c,atol=4.e-15)
    expected=np.stack((3.*c-b,2.*(a+b),2.*a,2.*c),axis=1)
    np.testing.assert_allclose(D[:,:,1,1],expected,atol=4.e-14,rtol=1.e-13)
