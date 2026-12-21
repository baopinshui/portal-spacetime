"""Independent continuum constraint checks. Run with python portal_nr/test_initial.py."""
import numpy as np

if __package__:
    from .initial import data
else:
    from initial import data


D = 2*np.pi/.18
L = np.pi/2


def _geometry(x, y):
    b = L-np.cos(x)
    p = 1+b*np.cos(y)/D
    return np.stack((np.ones_like(b), b, p), axis=-1)


def _k(x, y, z, amp, m, cx, cy, radius):
    mod = 1 + .3*np.cos(m*z/D) + .2*np.sin((m+2)*z/D) if m else 1
    rr = (x-cx)**2 + (y-cy)**2
    return np.where(rr.real < radius**2, amp*mod*(1-rr/radius**2)**8, 0)


def _project(x, y, z, args, *, causal=False, fields=None):
    k, plus, minus = fields if fields is not None else data(x, y, z, D, *args, causal=causal)
    np.testing.assert_allclose(k, _k(x, y, z, *args), rtol=3e-14, atol=1.e-15)
    scale = _geometry(x, y)
    _, b, p = scale.T
    # R^(3) for a warped product of (dx^2+b^2 dy^2) and a circle of
    # scale p. Rank one K has (tr K)^2 - tr(K^2)=0.
    bp, bpp = np.sin(x), np.cos(x)
    lap_p = (bpp + (bp**2-1)/b)*np.cos(y)/D
    R3 = -2*bpp/b - 2*lap_p/p
    # Complex step differentiates the curvature profile and spatial volume
    # independently. In coordinates j_x=d_x(k*sqrt(g))/sqrt(g)-d_x(k).
    h = 1.e-24j
    kx = _k(x+h, y, z, *args)
    jx = ((kx*_geometry(x+h, y).prod(axis=-1)).imag/scale.prod(axis=-1) - kx.imag)/h.imag
    jy = -_k(x, y+h, z, *args).imag/h.imag
    jz = -_k(x, y, z+h, *args).imag/h.imag
    j = np.stack((jx, jy, jz), axis=-1)

    # Direct covariant T_00 and -T_0i from the prescribed action. Do not use
    # either of the H, P matrices or the velocity inversion in this test.
    c, q = np.cos(x), np.cos(y)
    ell = np.hypot(c, L*q)
    w = (ell**2 + 8*c*L*q)/(ell*(1-c) + ell**2 + 8*c*L*q)
    a, t = c/b, c*q/(D*p)
    I = np.eye(3)
    W = np.stack((-a-t, -a+a*t, -t+a*t), axis=-1)[:, :, None]*I
    rhs_E = np.zeros_like(x)
    rhs_j = np.zeros_like(j)
    vmax = 0.
    for sig, flow in [(1, plus), (-1, minus)]:
        v = -scale*flow.T
        vmax = max(vmax, np.linalg.norm(v, axis=1).max())
        B = I-v[:, :, None]*v[:, None, :]
        density = np.sqrt(np.linalg.det(B))
        if causal:
            # Direct differentiation of the determinant potential, with
            # the original 12 J term left separate from the elastic part.
            potential = 12*density + 1.5*(np.trace(B,axis1=1,axis2=2)
                                         +density**2-4*density)
            derivative = 3*I + (6*density + 3*density**2)[:,None,None]*np.linalg.inv(B)
        else:
            potential = 12*density + .75*((B-I)**2).sum(axis=(1,2))
            derivative = 12*density[:, None, None]*np.linalg.inv(B) + 3*(B-I)
        U = .25*(W*B).sum(axis=(1,2)) + sig*w*potential
        M = W/2 + sig*w[:, None, None]*derivative
        Mv = np.einsum('nij,nj->ni', M, v)
        rhs_E += U + np.sum(v*Mv, axis=1)
        rhs_j -= Mv*scale
    ham = np.max(abs(R3 - 2*rhs_E))
    mom = np.max(abs((j-rhs_j)/scale))
    assert ham < 1.e-13 and mom < 1.e-13 and vmax < 1.
    if fields is None:
        print(f'{len(k)} nodes, mode {args[1]}, causal={causal}, max speed {vmax:.6g}, '
              f'Hamiltonian {ham:.4g}, momentum {mom:.4g}')
    return vmax,ham,mom


def test_constraints():
    rng = np.random.default_rng(1102)
    x,y,z = rng.uniform(-1.,1.,(3,10000))
    # Both lines where W_phi passes through zero.
    x[:400] = np.tile([np.arccos(np.pi/4), -np.arccos(np.pi/4)], 200)
    z *= D*np.pi
    for causal in (False, True):
        _project(x,y,z,(.05,3,0.,0.,1.),causal=causal)
        _project(x,y,z,(.03,0,0.,0.,1.),causal=causal)
        _project(1.22+.33*x, -.98+.33*y, z, (-.026,7,1.22,-.98,.34),causal=causal)


def test_production_grid():
    # All 65*65*128 points including the rest region and the zero-inertia
    # corners. Project in slabs to keep the direct 3x3 tensors small.
    xy = np.linspace(-L,L,65)
    x,y,z = np.broadcast_arrays(xy[:,None,None],xy[None,:,None],
                                (2*np.pi*D/128)*np.arange(128)[None,None,:])
    args = (.008,3,.18,-.09,1.17)
    old = data(x,y,z,D,*args)
    for causal in (False,True):
        fields = data(x,y,z,D,*args,causal=causal)
        np.testing.assert_array_equal(fields[0],old[0])
        for v0,v in zip(old[1:],fields[1:]):
            if causal:
                assert not np.array_equal(v0,v)
            else:
                np.testing.assert_array_equal(v0,v)
            assert not np.any(v[:, fields[0]==0])
        peak = np.zeros(3)
        for i in range(0,len(xy),4):
            sl = slice(i,i+4)
            nodes = tuple(a[sl].ravel() for a in (x,y,z))
            slab = (fields[0][sl].ravel(),*(v[:,sl].reshape(3,-1) for v in fields[1:]))
            peak = np.maximum(peak, _project(*nodes,args,causal=causal,fields=slab))
        print(f'{x.size} nodes, causal={causal}, max speed {peak[0]:.6g}, '
              f'Hamiltonian {peak[1]:.4g}, momentum {peak[2]:.4g}')


def test_grid():
    x = np.linspace(-np.pi, np.pi, 65)[:, None, None]
    y = np.linspace(-np.pi, np.pi, 49)[None, :, None]
    z = np.linspace(0, 2*D*np.pi, 65)[None, None, :]
    for q in data(x,y,z,D,0.,0):
        assert not np.any(q)
    k, plus, minus = data(x,y,z,D,.05,3,.12,-.09,.7)
    assert k.shape == (65,49,65) and plus.shape == minus.shape == (3,65,49,65)
    outside = (abs(x) >= L) | (abs(y) >= L)
    for q in (k[None], plus, minus):
        assert q.dtype == np.float64 and q.flags.c_contiguous and np.isfinite(q).all()
        assert not np.any(q[:, outside[:,:,0], :])
        np.testing.assert_allclose(q[...,0], q[...,-1], atol=1.e-15)
    # Flattened batched evaluation versus short z-slices.
    for j in (0, 16, 32, 43, 56, 64):
        short = data(x,y,z[0,0,j],D,.05,3,.12,-.09,.7)
        for s,q in zip(short,(k, plus, minus)):
            np.testing.assert_allclose(s[...,0], q[...,j], atol=1.e-15)
    with np.testing.assert_raises(ValueError):
        data(x,y,z,D,.01,3,.7,0.,1.)
    with np.testing.assert_raises(ValueError):
        data(0.,.2,0.,D,12.,3)
    with np.testing.assert_raises(ValueError):
        data(np.nan,.2,0.,D,.01,3)


if __name__ == '__main__':
    test_constraints()
    test_production_grid()
    test_grid()
    print('Initial data checks passed.')
