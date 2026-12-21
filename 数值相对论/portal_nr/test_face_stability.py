"""Continuum face counterexamples and independent material-frame checks."""
import numpy as np
import pytest

from face_stability import evaluate, edge, ETA_LIMIT, GAMMA_LIMIT


def _z(s, t, p, m, w):
    # w is the squared projection on the small principal direction.
    alpha = w/s + (1.-w)/t
    beta = w*s + (1.-w)*t
    a = 1. + m*alpha
    return p - beta + 4.*m/(a + np.sqrt(a*(1.+m/p)))


def _reference(B, C, axis):
    # Explicit spatial stress and normal. Use a different square root of B
    # from the Cholesky factor used by the implementation.
    values, vectors = np.linalg.eigh(B)
    F = (vectors*np.sqrt(values)) @ vectors.T
    Y = F.T @ C @ F
    normal = F[axis]/np.linalg.norm(F[axis])
    raw = Y - .5*(np.trace(Y)-3.*np.linalg.det(B))*np.eye(3)
    traction = np.linalg.norm(raw @ normal)

    # Directly solve the generalized tangential eigenproblem.
    keep = np.arange(3) != axis
    G = np.linalg.inv(B)[keep][:, keep]
    T = C[keep][:, keep]
    s, t = np.sort(np.linalg.eigvals(np.linalg.solve(G, T)))
    p = (s+t)/(1.+3.*s*t/np.linalg.det(C))
    m = 3.*s*t*p/np.linalg.det(C)
    # Scalar interval search over both principal and oblique directions.
    a, b = 0., 1.
    for _ in range(96):
        l, r = (2*a+b)/3., (a+2*b)/3.
        if _z(s,t,p,m,l) < _z(s,t,p,m,r):
            b = r
        else:
            a = l
    return (s, t, p, m, min(s,p)/m, traction,
            min(_z(s,t,p,m,k) for k in (0., (a+b)/2., 1.)))


def test_rest_and_equal_compression():
    # On a free isotropic face the normal stretch is fixed by the two
    # tangential stretches. Include the exact negative-energy witness.
    lam = np.array([1., .5, .5443047372, .5443047374])
    b = lam**-2
    B = np.array([np.diag([2.*v/(1.+v*v), v, v]) for v in b])
    C = np.broadcast_to(3.*np.eye(3), B.shape)
    face = evaluate(B,C,0)
    np.testing.assert_allclose(face['traction'],0.,atol=1.e-14)
    np.testing.assert_allclose(face['impedance'][:2], [3.,-172./119.],atol=1.e-14)
    assert face['eta'][0] > ETA_LIMIT
    assert face['impedance'][2] < 0. < face['impedance'][3]
    assert face['eta'][3] < ETA_LIMIT  # sufficient bound is not necessary


def test_oblique_instability_at_unit_density():
    # Both principal directions have positive impedance. In between there
    # is a genuine negative minimum even though J=1.
    b = .02/(99.+np.sqrt(99.**2+.04))
    B = np.diag([100.,99.+b,b])[None]
    C = 3.*np.eye(3)[None]
    np.testing.assert_allclose(np.linalg.det(B),1.)
    face = evaluate(B,C,1)
    s,t,p,m = (face[k][0] for k in ('s','t','p','m'))
    assert face['traction'][0] < 1.e-12
    assert min(_z(s,t,p,m,k) for k in (0.,1.)) > 0.
    w = face['small_axis_weight'][0]
    assert 0. < w < 1. and face['impedance'][0] < _z(s,t,p,m,.005) < -1.
    np.testing.assert_allclose(_z(s,t,p,m,w),face['impedance'][0],atol=1.e-12)
    np.testing.assert_allclose(_reference(B[0],C[0],1)[-1],face['impedance'][0],atol=1.e-12)


@pytest.mark.parametrize('axis',[0,1])
def test_rotated_anisotropic_faces(axis):
    rng = np.random.default_rng(321)
    def matrices():
        v = rng.normal(size=(96,3,3))
        return v @ v.swapaxes(1,2) + .15*np.eye(3)
    B,C = matrices(),matrices()
    face = evaluate(B,C,axis)
    ref = np.array([_reference(b,c,axis) for b,c in zip(B,C)])
    keys = ('s','t','p','m','eta','traction','impedance')
    np.testing.assert_allclose(np.stack([face[k] for k in keys],axis=1),
                               ref,rtol=2.e-11,atol=2.e-12)
    assert all(x.shape==(len(B),) for x in face.values())
    # Alter the normal and shear parts of the input Gram matrix leaving
    # all observations except raw traction unchanged.
    G = np.linalg.inv(B)
    G[:,axis,axis] += 2.
    G[:,axis,2] += .1
    G[:,2,axis] += .1
    second = evaluate(np.linalg.inv(G),C,axis)
    for k in keys:
        if k != 'traction':
            np.testing.assert_allclose(second[k],face[k],rtol=2.e-11,atol=2.e-12)
    assert np.max(abs(second['traction']-face['traction'])) > .1
    assert np.all(face['impedance'][face['eta']>ETA_LIMIT]>0.)


def test_edge_preserves_ring_length():
    B = np.array([np.eye(3),np.diag([1.,1.,3.]),[[1.,0.,1.],[0.,1.,0.],[1.,0.,3.]]])
    e = edge(B)
    np.testing.assert_allclose(e['gamma'], 1./np.linalg.inv(B)[:,2,2])
    np.testing.assert_allclose(e['deviation'],[0.,0.,np.sqrt(3.)],atol=1.e-14)
    np.testing.assert_allclose(e['margin'],GAMMA_LIMIT-np.array([1.,3.,2.]))
    assert e['margin'][1] < 0. < e['margin'][2]


def test_invalid_batches():
    a = np.eye(3)[None]
    assert evaluate(a[:0],a[:0],1)['eta'].shape == (0,)
    for B in (a[0],-a,a*float('nan'),a+np.triu(a+1.,1)):
        with pytest.raises(ValueError):
            evaluate(B,a,0)
        with pytest.raises(ValueError):
            edge(B)
    with pytest.raises(ValueError):
        evaluate(a,a,2)
    with pytest.raises(ValueError):
        evaluate(a,a[:0],1)
