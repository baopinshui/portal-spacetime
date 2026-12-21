"""Space and time jets require real active data at both completed endpoints."""
from types import SimpleNamespace
import numpy as np
import pytest
if __package__:
    from . import impact_bridge_rays as rays, impact_bridge_slicing as sc
    from . import impact_bridge_exterior as ext
    from .test_impact_bridge_volume import incoming
else:
    import impact_bridge_rays as rays, impact_bridge_slicing as sc
    import impact_bridge_exterior as ext
    from test_impact_bridge_volume import incoming


def _seams(h,x):
    ray=rays.audit.Ray(h,7,start=x)
    d=rays.audit._seams(h,ray)
    assert d['interior_knots']==1
    assert all(d[k]==0. for k in ('metric_jump','derivative_jump','rhs_jump','frequency_jump'))
    assert np.max(abs(ray.null))<5.e-11


def _finite(h,x):
    y=np.r_[h.t[-1]-.3*(h.t[-1]-h.t[-2]),x]
    step=1.e-7
    def value(p):return h.sample(p[0],p[1:])[0]
    fd=np.array([(value(y+i)-value(y-i))/(2.*step) for i in np.eye(4)*step])
    np.testing.assert_allclose(h.sample(y[0],x)[1],fd,rtol=2.e-8,atol=8.e-9)


@pytest.mark.parametrize('central',[True,False])
def test_fine_spacetime_polynomial_and_common_clock(central):
    g,c=incoming(central)
    name='central' if central else 'outer'
    b=SimpleNamespace(grid=g,children=[c],disk=None,exterior=None)
    s0=g.s
    scale=1. if central else c.pair.gamma
    rate=np.diag([scale,1.,1.,1.])
    dt=1.e-5
    x0=c.xyz.reshape(-1,3).mean(axis=0)
    x,y,z=np.moveaxis((c.xyz-x0)/c.mesh.dx,-1,0)
    p=1.e-7*(1.+x*y+z*z+x*y*z)
    E=np.ones((4,4))-np.eye(4)
    for j,t in enumerate((0.,.7,1.9)):
        g.s=s0+t*dt
        c.t=g.s if central else (g.s-g.rim.exterior_zero())*scale
        g.steps=2*j
        time=(g.s-s0)/dt
        c.state[0][:]=(p*(time+time**3))[...,None,None]*E
        c.state[1][:]=(p*((1.+3.*time**2)/(dt*scale)))[...,None,None]*E
        if j==0:
            hist=rays.History(b,name)
            g.steps+=1
            with pytest.raises(ValueError):hist.capture(b)
        else:hist.capture(b)
    x,y,z=.243,.591,.213
    xyz=x0+c.mesh.dx*np.array([x,y,z])
    s=s0+1.2*dt
    t=(s-s0)/dt
    h=1.e-7*(1.+x*y+z*z+x*y*z)
    G=rate@E@rate
    dh=1.e-7*np.array([y+y*z,x+x*z,2.*z+x*y])/c.mesh.dx
    u,d=hist.sample(s,xyz,full=False)
    np.testing.assert_allclose(u,h*(t+t**3)*G,rtol=5.e-12,atol=2.e-21)
    np.testing.assert_allclose(d[0],h*(1.+3.*t*t)/dt*G,rtol=5.e-12,atol=1.e-15)
    np.testing.assert_allclose(d[1:],dh[:,None,None]*(t+t**3)*G,rtol=5.e-12,atol=2.e-15)
    _seams(hist,xyz)
    with pytest.raises(ValueError):hist.sample(hist.t[0]-1.e-9,xyz)
    with pytest.raises(ValueError):hist.sample(hist.t[-1],xyz,interval=0)


def test_live_charts_analytic_jets_and_dead_donors():
    tilt=sc.Slicing(rays.at.Atlas(core=.042,shoulder=.060))
    g=ext.bg.Collar(ext.bg.bridge.Rim(slicing=tilt),n=8,nz=32,guard=12,s=0.)
    d=ext.central.Disk(g,layers=7)
    e=ext.Exterior(g,d)
    b=SimpleNamespace(grid=g,disk=d,exterior=e,children=())
    coords={'collar':[.01234,.00321,.93],'disk':[.003,.93,.056],
            'outward':[.003,.93,.056],'exterior':[-2.,.93,.74]}
    records={}
    for j,s in enumerate((0.,.0001,.00022)):
        graph=e.graph(s)
        for site,live in zip(graph.sites,graph.active):
            site.s=s
            site.steps=2*j
            for data in site.state[:2]:
                data[~live]=np.nan
                data[live]=0.
            site.state[0][...,1,1][live]=s*s
            site.state[1][...,1,1][live]=2.*s
        for key in coords:
            if j:records[key].capture(b)
            else:records[key]=rays.History(b,key)
    for key,x in coords.items():
        _finite(records[key],x)
        _seams(records[key],x)
    # An excision is never silently interpreted as a zero dynamic field.
    with pytest.raises(ValueError,match='inactive'):
        records['exterior'].sample(.0001,[2.54,.93,.322])
    # A single changed endpoint cannot be used across a handoff either.
    h=records['disk']
    g.s=d.s=e.s=e.outward.s=.0003
    g.steps=d.steps=e.steps=e.outward.steps=6
    e.graph(g.s).active[1][tuple(np.array(d.active.shape)//2)]=False
    h.capture(b)
    assert len(h.t)==3
    with pytest.raises(ValueError,match='inactive'):
        h.sample(.00025,[.01,.01,.01])
    with pytest.raises(ValueError):h.sample(0.,coords['disk'])
