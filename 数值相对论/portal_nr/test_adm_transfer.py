"""Small CUDA action checks for signature-preserving moving-cell transfer."""
import itertools

import numpy as np
import pytest

if __package__:
    from . import adaptive, adm, geometry
    from .solver import Config, Solver
else:
    import adaptive, adm, geometry
    from solver import Config, Solver


PAIR = np.triu_indices(4)
MULT = np.where(PAIR[0] == PAIR[1], 1., 2.)


def solver(ale):
    c = Config(sx=6, sy=8, nz=6, mode=0, dt=.004, amp=0.)
    q = adaptive.build(c, adaptive.Policy(epoch=16), rim_planes=24)

    def refine(axis, labels):
        mid = .5*(labels[1:]+labels[:-1])
        return np.sort(np.r_[axis, mid[abs(mid) > .5]])

    q.adapt(refine(q.x, q.rx), refine(q.y, q.ry))
    if ale:
        q.info['ale_axes'] = [(r+.04*np.cos(r)).tolist() for r in (q.rx, q.ry)]
    q.info['adm_transfer'] = True
    return Solver(c, mesh=q, cut=True, causal=True, warn_surface=True)


def weights(axis, lo, hi):
    # Integrate line segments by independent trapezoids in physical coordinates.
    h = np.diff(axis)
    l = np.clip((lo[:, None]-axis[:-1])/h, 0., 1.)
    r = np.clip((hi[:, None]-axis[:-1])/h, 0., 1.)
    fraction = (r-l)*h/(hi-lo)[:, None]
    mid = .5*(r+l)
    w = np.zeros((len(lo), len(axis)))
    w[:, :-1] += fraction*(1.-mid)
    w[:, 1:] += fraction*mid
    order = np.argsort(-w)[:, :np.count_nonzero(w, axis=1).max()]
    return order, np.take_along_axis(w, order, axis=1)


class Action:
    """Reference quadrature independent of the CUDA edge and force algebra."""
    def __init__(self, s):
        self.q = q = s.mesh
        self.base = geometry.metric(q.x[:, None], q.y[None, :], q.D)[0][PAIR][..., None]
        self.axes = [np.asarray(r) for r in q.info.get('ale_axes', (q.rx, q.ry))]
        p, i, j, k = np.indices((2, *q.body)).reshape(4, -1)
        self.sign = 1.-2*p
        self.z = k
        self.xy = np.stack((self.axes[0][i], self.axes[1][j]), axis=1)
        self.index = np.arange(len(p))
        self.nb = np.empty((len(p), 2, 3), int)
        h = np.full(self.nb.shape, q.dz)
        for d, (a, n, stride) in enumerate(((i, q.mx, q.my*q.c.nz), (j, q.my, q.c.nz))):
            for side in range(2):
                b = np.clip(a+2*side-1, 0, n-1)
                self.nb[:, side, d] = self.index+(b-a)*stride
                h[:, side, d] = abs(self.axes[d][b]-self.axes[d][a])
        for side in range(2):
            self.nb[:, side, 2] = self.index-k+(k+2*side-1) % q.c.nz
        # Duplicate the inward edge on each free face, with half weights.
        octants = np.array(list(itertools.product((0, 1), repeat=3)))
        available = h[:, octants, np.arange(3)] > 0.
        sides = np.where(available, octants, 1-octants)
        select = (self.index[:, None, None], sides, np.arange(3))
        self.corners = self.nb[select]
        self.h = (2*sides-1)*h[select]
        w = abs(self.h).prod(axis=2)
        self.weights = w / w.sum(axis=1, keepdims=True)
        b, p, rx, ry, rz, self.w, self.vol = s.coef.get()[:7, i, j]
        self.scale = np.stack((np.ones_like(b), b, p), axis=1)
        self.rho = self.sign[:, None]*np.stack((rx, ry, rz), axis=1)+3.*self.w[:, None]

    def metric(self, u, field):
        q = self.q
        xy = self.xy+u[:, :2]
        ref = geometry.metric(*xy.T, q.D)[0][PAIR]
        ix, wx = weights(q.x, *(.5*(xy[:, 0]+xy[self.nb[:, side, 0], 0]) for side in (0, 1)))
        iy, wy = weights(q.y, *(.5*(xy[:, 1]+xy[self.nb[:, side, 1], 1]) for side in (0, 1)))
        z = self.z+u[:, 2]/q.dz
        t = z-np.floor(z)
        iz = (np.floor(z).astype(int)[:, None]+np.arange(-1, 3)) % q.c.nz
        wz = np.stack([-.5*t*(1-t)**2, 1-2.5*t**2+1.5*t**3,
                       .5*t+2*t**2-1.5*t**3, -.5*t**2*(1-t)], axis=1)
        w = wx[:, :, None, None]*wy[:, None, :, None]*wz[:, None, None, :]
        node = adm.encode(field, self.base)
        a = node[:, ix[:, :, None, None], iy[:, None, :, None], iz[:, None, None, :]]
        sample = adm.decode((a*w).sum(axis=(2, 3, 4)), ref)
        sample[:10] += ref
        g = np.empty((len(sample)//10, len(u), 4, 4))
        i, j = PAIR
        g[:, :, i, j] = g[:, :, j, i] = sample.reshape(len(g), 10, -1).transpose(0, 2, 1)
        return g

    def value(self, g, u, v):
        F = np.eye(3)+((u[self.corners]-u[:, None, None, :])/self.h[..., None]).swapaxes(-1, -2)
        projection = np.concatenate((-v[:, :, None], np.broadcast_to(np.eye(3), (len(v), 3, 3))), axis=2)
        gradients = self.scale[:, None, :, None]*(np.linalg.inv(F)@projection[:, None])
        B = gradients@np.linalg.inv(g)[:, None]@gradients.swapaxes(-1, -2)
        J = np.sqrt(np.linalg.det(B))
        potential = .5*np.einsum('ni,nqii->nq', self.rho, B)+self.w[:, None]*(6.*J+1.5*J**2)
        return (-self.vol*np.sqrt(-np.linalg.det(g))/self.scale.prod(axis=1)
                *(np.linalg.det(F)*self.weights*potential).sum(axis=1))


def derivative(f, h=3.e-5):
    return (8*(f(h)-f(-h))-(f(2*h)-f(-2*h)))/(12*h)


@pytest.mark.parametrize('ale', [False, True])
def test_action_and_clock(ale):
    s = solver(ale)
    q = s.mesh
    a = Action(s)
    s._matter(0.)
    s._check('static ADM assembly')
    assert not s.Macc.get().any()
    assert not (s.T.get()-s.restT.get()[..., None]).any()

    rng = np.random.default_rng(323)
    U = rng.normal(scale=.014, size=s.U.shape)
    U[1:4] += np.array([.08, -.04, .06])[:, None, None, None]
    m = rng.normal(scale=.007, size=s.M.shape)
    u, v = np.split(m.reshape(6, -1).T, 2, axis=1)
    u[:, 0] += .104*a.sign-.165*a.xy[:, 0]
    u[:, 1] += .112*a.sign+.09*a.xy[:, 1]
    u[:, 2] += .36*q.dz*a.sign
    v *= 6.
    s.U.set(U)
    s.M.set(m)
    s._matter(0.)
    s._check('moving ADM assembly')
    buf = s.buf.get().reshape(66, -1)
    field = U[:10]
    g, = a.metric(u, field)
    four = np.column_stack((np.ones(len(v)), v))
    cov = np.einsum('nij,nj->ni', g, four)
    lapse2 = -1./np.linalg.inv(g)[:, 0, 0]
    i, j = np.triu_indices(3)
    gamma = g[:, i+1, j+1]
    np.testing.assert_allclose(buf[56], lapse2, atol=1.e-13, rtol=0.)
    np.testing.assert_allclose(buf[57:60].T, cov[:, 1:], atol=1.e-13, rtol=0.)
    np.testing.assert_allclose(buf[60:66].T, gamma, atol=1.e-13, rtol=0.)
    np.testing.assert_allclose(buf[42], -(cov*four).sum(1), atol=1.e-13, rtol=0.)
    assert np.all((buf[49] > 0.) & (buf[49] <= buf[48]))

    # Signed virtual work of a grid metric variation, including the two
    # Cholesky Jacobians, asymmetric hats, physical areas and angular seam.
    direction = rng.normal(size=field.shape)
    _, dg = a.metric(u, np.concatenate((field, direction)))
    eps = 1.e-24
    rhs = a.sign @ (a.value(g+1j*eps*dg, u, v).imag/eps)
    area = np.gradient(q.x)[:, None, None]*np.gradient(q.y)[None, :, None]/(q.dx*q.dy)
    lhs = .5*MULT @ (s.T.get()*direction*area).sum(axis=(1, 2, 3))
    np.testing.assert_allclose(lhs, rhs, atol=2.e-11, rtol=2.e-12)

    # Material force = dL/dY - d/dtau(dL/dV) at fixed acceleration.
    # Differentiate the entire footprint, including neighboring endpoints.
    du = rng.normal(scale=.25, size=u.shape)
    def vary(h):
        y = u+h*du
        return a.value(a.metric(y, field)[0], y, v)

    def move(t):
        y = u+t*v
        gt = a.metric(y, field+t*U[10:])[0]
        momentum = a.value(gt, y, v+1j*eps*du).imag/eps
        speed = -np.einsum('ni,nij,nj->n', four, gt, four)
        return np.stack((momentum, speed))

    transport, sd = derivative(move)
    np.testing.assert_allclose(buf[55], sd, atol=2.e-10, rtol=0.)
    accel = s.Macc[3:].get().reshape(3, -1).T/q.dt
    invmass = buf[21:30].T.reshape(-1, 3, 3)
    rest = np.repeat(s.restF.get().reshape(3, -1).T, q.c.nz, axis=0)
    force = np.linalg.solve(invmass, accel[..., None])[..., 0]+rest
    observed = (du*force).reshape(2, -1).sum(1)
    expected = (derivative(vary)-transport).reshape(2, -1).sum(1)
    np.testing.assert_allclose(observed, expected, atol=2.e-8, rtol=0.)


@pytest.mark.parametrize('ale',[False,True])
def test_transport_canonical_momentum(ale):
    """Independent complex-step derivative of the discrete material action."""
    s=solver(ale)
    a=Action(s)
    rng=np.random.default_rng(314)
    m=rng.normal(scale=.006,size=s.M.shape)
    u,v=np.split(m.reshape(6,-1).T,2,axis=1)
    u[:,0]-=.08*a.xy[:,0]
    u[:,2]+=.17*a.q.dz*a.sign
    U=rng.normal(scale=.001,size=s.U.shape)
    U[1]+=.035
    g,=a.metric(u,U[:10])
    # Each vertex is just inside its original cone. Changing lapse,
    # shift and spatial stretching makes some old tangents spacelike.
    sp=g[:,1:,1:]
    beta=np.linalg.solve(sp,g[:,1:,0,None])[...,0]
    alpha=np.sqrt(-1./np.linalg.inv(g)[:,0,0])
    v[:]=rng.normal(size=v.shape)
    v*=((.998*alpha)/np.sqrt(np.einsum('ni,nij,nj->n',v,sp,v)))[:,None]
    v-=beta
    s.M.set(m)
    s.U.set(U)
    s._matter(0.)
    s._check('old velocities')
    ident=s.projected_velocity()
    assert ident['max_scaled_defect']<2.e-11
    np.testing.assert_allclose(s.Macc[:3].get().reshape(3,-1).T,v,atol=2.e-12,rtol=0.)
    W=U.copy()
    W[0]+=.012
    W[1]+=.021
    W[5]-=.014
    W[7]+=.037
    new,=a.metric(u,W[:10])
    four=np.column_stack((np.ones(len(v)),v))
    assert np.max(np.einsum('ni,nij,nj->n',four,new,four))>0.
    s.U.set(W)
    info=s.projected_velocity()
    assert info['min_normal_margin']>0.
    assert np.array_equal(m,s.M.get())
    vn=s.Macc[:3].get().reshape(3,-1).T
    four[:,1:]=vn
    assert np.max(np.einsum('ni,nij,nj->n',four,new,four))<0.
    for direction in np.eye(3):
        eps=1.e-24
        p=a.value(g,u,v+1j*eps*direction).imag/eps
        pn=a.value(new,u,vn+1j*eps*direction).imag/eps
        np.testing.assert_allclose(pn,p,atol=1.e-10,rtol=1.e-10)


def test_negative_cubic_lobe_and_invalid_gravity_node():
    s = solver(False)
    q = s.mesh
    # The angular cubic has weight -1/16 at the outer node. Ordinary
    # interpolation would produce g11=-1 and g00=+1 at the central particle.
    m, field = s.M.get(), s.U.get()
    m[2] = .5*q.dz
    field[4, :, :, -1] = 32.
    field[0, :, :, -1] = -32.
    s.M.set(m)
    s.U.set(field)
    s._matter(0.)
    s._check('negative cubic lobe')
    center = s.buf.get()[:, 0, q.mx//2, q.my//2, 0]
    np.testing.assert_allclose(center[[42, 56, 60]], 33.**(-1./16), atol=1.e-14, rtol=0.)
    # A truly invalid input node must still stop the calculation.
    field[4, q.nx//2, q.ny//2, 0] = -2.
    s.U.set(field)
    s._matter(0.)
    assert s.fail.get()[0] == 4
