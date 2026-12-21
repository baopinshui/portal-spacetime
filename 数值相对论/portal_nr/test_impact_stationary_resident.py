"""Device interpolation, outer radiation and RK rounding on the v17 atlas."""
from types import SimpleNamespace
import numpy as np
if __package__:
    from . import impact_stationary_resident as dev,impact_stationary_full as full
    from . import impact_stationary_radiation as radiation
else:
    import impact_stationary_resident as dev,impact_stationary_full as full
    import impact_stationary_radiation as radiation

cp=dev.cp


def test_spline_and_rate():
    rnd=np.random.default_rng(741)
    nx,ny,nz=9,10,12
    t=2048
    h=.0375
    x0=np.array([-.1,-.2,-2*h])
    p=rnd.uniform([1,1,2],[nx-2,ny-2,nz+2],(t,3))*h+x0
    a,b=rnd.normal(size=(2,nx,ny,nz,4,4))
    u=cp.empty(t*64)
    v=cp.empty_like(u)
    status=cp.zeros(1,dtype=cp.int32)
    dev._call('spline',t*16,cp.asarray(p),cp.asarray(a),cp.asarray(b),u,v,np.int32(t),
              *map(np.int32,(nx,ny,nz)),np.float64(h),*map(np.float64,x0),np.int32(1),status)
    assert not status.get()[0]
    bg=full.sg.bg
    refs=bg.mesh.gather_pair(bg._periodic(a,2),bg._periodic(b,2),p,h,x0)
    for d,(x,y) in zip((u,v),refs):
        np.testing.assert_array_equal(d.get(),np.concatenate((x.ravel(),y.ravel())))


def test_radiation_with_shift_and_diagonal_edges():
    rng=np.random.default_rng(123)
    site=SimpleNamespace(dx=.1)
    shape=(11,13,9)
    site.xyz=np.moveaxis(np.indices(shape),0,-1)-(np.array(shape)-1)/2
    site.xyz*=site.dx
    normals=np.sign(site.xyz)*(abs(site.xyz)==abs(site.xyz[0,0,0]))
    site.edge=np.nonzero(np.any(normals,axis=-1))
    site.normal=normals[site.edge]
    site.normal/=np.linalg.norm(site.normal,axis=1)[:,None]
    f=SimpleNamespace(site=site,h=site.dx,active=np.ones(shape,bool))
    g,v,a=rng.normal(scale=.017,size=(3,*shape,4,4))
    g=g+g.swapaxes(-1,-2)+np.diag([-1.,1.,1.,1.])
    d=cp.asarray(a)
    dev.Outer(f).update(cp.asarray(g),cp.asarray(v),d,f)
    radiation.response(site,g,v,a)
    np.testing.assert_array_equal(d.get(),a)


def test_rk3():
    rng=np.random.default_rng(3)
    x,a,b,c=rng.normal(size=(4,12,8,13,4,4))
    h=np.float64(.0001456)
    i,j,k,l=map(cp.asarray,(x,a,b,c))
    np.testing.assert_array_equal(dev._combine(i,j,h).get(),full._axpy(x,a,h))
    np.testing.assert_array_equal(dev._combine(i,j,h,k,l).get(),full._stage(x,a,b,c,h))
