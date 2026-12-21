"""Geometric coverage and manufactured large-shift tests at the chart join."""
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from . import blocks,cartesian,geometry,normal_donor
else:
    import blocks,cartesian,geometry,normal_donor


def test_normal_transfer_geometry():
    q=SimpleNamespace(x=np.linspace(-6.9,6.9,71),y=np.linspace(-7.2,7.2,79),
                      nx=71,ny=79,c=SimpleNamespace(nz=16),D=2*np.pi/.6,
                      info=dict(exterior_until=6.81,adm_transfer=True))
    q.z=np.arange(q.c.nz)*2*np.pi*q.D/q.c.nz
    spec=blocks.layout(q,h=1.,cut=4.)
    levels=[blocks.Level(spec,q.D,f) for f in (False,True)]
    slot,site,sheet,xyz,J=normal_donor.points(q)
    a,b,c=np.unravel_index(site,(q.nx,q.ny,q.c.nz))
    axis=slot//q.c.nz>=2*q.ny
    x=np.where(axis,q.x[a],np.where(a==1,2*q.x[0]-q.x[1],2*q.x[-1]-q.x[-2]))
    y=np.where(axis,np.where(b==1,2*q.y[0]-q.y[1],2*q.y[-1]-q.y[-2]),q.y[b])
    assert np.all(np.where(axis,(b==1)|(b==q.ny-2),(a==1)|(a==q.nx-2)))
    s,X,Y,Z,K=cartesian.forward(x,y,q.z[c],q.D)
    np.testing.assert_array_equal(sheet,s)
    np.testing.assert_allclose(np.stack((X,Y,Z),axis=-1),xyz)
    np.testing.assert_allclose(J,K)
    used=np.zeros(normal_donor.size(q),bool)
    for i,dst,where,(start,w),jac in normal_donor.donors(q,levels):
        l=levels[i]
        look=np.searchsorted(slot,dst)
        assert not used[dst].any()
        used[dst]=True
        np.testing.assert_array_equal(where,site[look])
        np.testing.assert_allclose(jac,J[look])
        # Check all 64 actual donor coordinates independently, including
        # cross-sheet halos. No extrapolation and no excised-site values.
        taps=np.indices((4,4,4)).reshape(3,-1)
        shifts=np.array([l.w*l.w,l.w,1])@taps
        ss,r=l.positions((start[:,None]+shifts).ravel())
        assert (levels[0].lookup(ss,r)>=0).all()
        assert (np.hypot(np.hypot(r[:,0],r[:,1])-q.D,r[:,2])>=spec['cut']).all()
        r=r.reshape(len(dst),64,3)
        assert np.all((r.min(1)<=xyz[look])&(r.max(1)>=xyz[look]))
        weight=np.prod(w[:,np.arange(3)[:,None],taps],axis=1)
        np.testing.assert_allclose(np.einsum('ij,ijk->ik',weight,r),xyz[look],
                                   rtol=0.,atol=1.e-12)
    assert used.sum()>len(slot)//2


def test_shift_uses_stage_cartesian_data():
    import adaptive,exterior,subcycle
    from solver import Config,Solver
    c=Config(sx=24,sy=24,nz=12,amp=0.,radius_m=1.2,dt=.004)
    p=adaptive.Policy(epoch=8)
    q=adaptive.build(c,p,smart=True)
    q.adapt(*[adaptive._grow(ref,h,q.D,n,7.95,p) for n,(ref,h) in
              enumerate(((q.rx,q.dx),(q.ry,q.dy)))])
    q.info['atlas']=blocks.layout(q)
    s=Solver(c,mesh=q,causal=True,cut=True)
    ext=exterior.Exterior(s)
    local=subcycle.Subcycle(s,ext)
    assert local.enabled
    local.stage()
    s._check('static')
    assert not np.any(s.normal_halo[10].get())
    # Select one live row on each side. Only that normal is supercritical.
    slots,sites,_,_,jac=normal_donor.points(q)
    ids=np.searchsorted(slots,q.c.nz*np.array([
        q.ny//2,q.ny+q.ny//2,2*q.ny+q.nx//2,2*q.ny+q.nx+q.nx//2]))
    x,y,z=np.unravel_index(sites[ids],q.shape)
    G=geometry.metric(q.x[x],q.y[y],q.D)[0][1:,1:].transpose(2,0,1)
    axes=np.array([0,0,1,1])
    beta=1.2*np.sqrt(np.linalg.inv(G)[np.arange(4),axes,axes])
    u=s.U.get()
    cov=G[np.arange(4),:,axes]*beta[:,None]
    u[0,x,y,z]=cov[np.arange(4),axes]*beta
    u[1:4,x,y,z]=cov.T
    s.U.set(u)
    local.stage()
    s._check('tilted')
    assert np.count_nonzero(s.normal_halo[10].get())==4
    first=s.Gacc.get()[10:,x,y,z].T
    T=np.arange(1.,11.)*.0001
    g=np.empty((4,4))
    a,b=np.triu_indices(4)
    g[a,b]=g[b,a]=T
    mat=np.broadcast_to(np.eye(4),(4,4,4)).copy()
    mat[:,1:,1:]=jac[ids]
    target=(mat.transpose(0,2,1)@g@mat)[:,a,b]
    # Only the transferred second-neighbor contribution changes.
    scale=[]
    for i,(v,j) in enumerate(zip((q.x,q.x,q.y,q.y),[x[0],x[1],y[2],y[3]])):
        out=abs(v[j+(1 if i%2 else -1)]-v[j])
        scale.append(-s.dt*beta[i]**2*.5/((v[j+1]-v[j-1])*out))
    for patch in ext.layers:
        data=patch.u.get()
        data[:10,patch.site.get()]=T[:,None]
        patch.u.set(data)
    local.stage()
    s._check('Cartesian donor')
    second=s.Gacc.get()[10:,x,y,z].T
    np.testing.assert_allclose(second-first,np.asarray(scale)[:,None]*target,atol=2.e-15)
    # Change the donor again and use the indexed coarse-stage path.
    for patch in ext.layers:patch.u.fill(0.)
    ext.exchange(False)
    local._rhs(local.outer,s.dt,0.,mode=1)
    s._check('indexed donor')
    np.testing.assert_allclose(s.Gacc.get()[10:,x,y,z].T,first,atol=2.e-15)
    # An atlas without a complete donor must still fail safely.
    s.normal_updates=[]
    s.normal_halo.fill(0.)
    local.stage()
    with pytest.raises(FloatingPointError,match='second normal donor'):
        s._check('missing donor')
