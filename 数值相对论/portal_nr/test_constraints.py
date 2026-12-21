"""Independent checks for the background-subtracted 3D Einstein constraints."""
import numpy as np

if __package__:
    from .constraints import check, _project
    from .geometry import L
    from .initial import data
else:
    from constraints import check, _project
    from geometry import L
    from initial import data


D = 2*np.pi/.18


def test_riemann():
    """Full Ricci tensor by complex-step derivatives of the connection.

    Test nonzero shifts and arbitrary spatial, time and mixed derivatives.
    The reference includes a nonzero d_tt g, while the production projection
    ignores it. No dependence on the reduced Einstein equations.
    """
    rng = np.random.default_rng(89)
    for _ in range(8):
        T = np.eye(4) + .12*rng.normal(size=(4,4))
        g = T.T@np.diag([-1.,1.,1.,1.])@T
        p = rng.normal(size=(4,4,4))
        p = .5*(p+p.swapaxes(1,2))
        q = rng.normal(size=(4,4,4,4))
        q = .5*(q+q.swapaxes(2,3))
        q = .5*(q+q.swapaxes(0,1))

        def gamma(G, P):
            C = np.empty((4,4,4), dtype=P.dtype)
            for b in range(4):
                for d in range(4):
                    C[:,b,d] = np.linalg.solve(G, (P[b,:,d]+P[d,:,b]-P[:,b,d])/2)
            return C

        C = gamma(g,p)
        h = 1.e-22j
        dC = np.array([gamma(g+h*p[a],p+h*q[a]).imag/h.imag for a in range(4)])
        Ric = (np.einsum('aadb->bd',dC)-np.einsum('daab->bd',dC)
               + np.einsum('aac,cdb->bd',C,C)-np.einsum('adc,cab->bd',C,C))
        mixed = np.linalg.solve(g,Ric)
        expected = mixed - .5*np.eye(4)*np.trace(mixed)
        q[0,0] = 0.
        i,j = np.triu_indices(4)
        actual, _, con = _project(g[...,None], p[...,None], q[:,:,i,j,None])
        np.testing.assert_allclose(con[...,0], C, atol=2.e-14)
        np.testing.assert_allclose(actual[:,0], expected[0], atol=5.e-14)


def test_static():
    """Includes x and y seams, exterior cross terms and the four rim corners."""
    n = 40
    h = 2*np.pi/n
    info = dict(spacing=[.01,h,h,2*np.pi*D/8],origin=[0.,-np.pi,-np.pi,0.],D=D)
    frame = np.zeros((20,n+1,n+1,8))
    stress = np.zeros_like(frame[:10])
    x = (-np.pi + h*np.arange(n+1))[:,None,None]
    y = (-np.pi + h*np.arange(n+1))[None,:,None]
    b = L-np.cos(x)
    p = 1+b*np.cos(y)/D
    J,t = np.cos(x)/b,np.cos(x)*np.cos(y)/(D*p)
    inside = (abs(x)<=L+1.e-12)&(abs(y)<=L+1.e-12)
    stress[0] = inside*(-J-t+J*t)
    stress[4] = -inside.astype(float)*J*t
    stress[7] = inside*t*b*b
    stress[9] = inside*J*p*p
    for stride in (1, 2, 7):
        result = check(frame,stress,info,stride)
        assert result['gauge_max'] < 1.e-13 and result['constraint_max'] < 1.e-13
    stress[2, 13, 24, 0] = .003
    result = check(frame,stress,info)
    assert result['einstein2_max'] == .003
    print('Static collar with both exterior regions passed.')


def _perturbed(n):
    nz = n//2
    h = 2.6/n
    info = dict(spacing=[.01,h,h,2*np.pi*D/nz],origin=[0.,-1.3,-1.3,0.],D=D)
    x = (-1.3+h*np.arange(n+1))[:,None,None]
    y = (-1.3+h*np.arange(n+1))[None,:,None]
    z = (2*np.pi*D/nz)*np.arange(nz)[None,None,:]
    k, vp, vm = data(x,y,z,D,.05,3)
    frame = np.zeros((20,*k.shape))
    frame[10],frame[14] = 2*k,-2*k
    # Reconstruct the covariant source directly from the signed action.
    c, u = np.cos(x),np.cos(y)
    b,p = L-c,1+(L-c)*u/D
    scale = (1.,b,p)
    J,t = c/b,c*u/(D*p)
    W = (-J-t,-J+J*t,-t+J*t)
    R = np.hypot(c,L*u)
    H = R+8*c*L*u/R
    w = H/(1+H-c)
    stress = np.zeros_like(frame[:10])
    for sig, vel in ((1.,vp),(-1.,vm)):
        v = [-scale[i]*vel[i] for i in range(3)]
        s = sum(ti*ti for ti in v)
        r = np.sqrt(1-s)
        U = .25*sum(a*(1-q*q) for a,q in zip(W,v)) + sig*w*(12*r + .75*s*s)
        stress[0] += U
        # M = diag(W/2 + 12*sigma*w*r) + sigma*w*(12/r-3) vv^T
        for i in range(3):
            Mv = (.5*W[i]+sig*w*(12*r+(12/r-3)*s))*v[i]
            stress[0] += Mv*v[i]
            stress[1+i] += Mv*scale[i]
        for slot, (i, j) in enumerate(zip(*np.triu_indices(3)),4):
            term = sig*w*(12/r-3)*v[i]*v[j]
            if i == j:
                term += .5*W[i]+sig*w*12*r-U
            stress[slot] += term*scale[i]*scale[j]
    result = check(frame,stress,info,stride=4)
    assert result['gauge_max'] < 1.e-13 and result['einstein0_max'] < 1.e-13
    assert result['einstein1_max'] < 1.e-13 and result['einstein3_max'] > 0.
    return result['constraint_rms']


def test_initial_convergence():
    rms = np.array([_perturbed(n) for n in (32,64,128)])
    orders = np.log2(rms[:-1]/rms[1:])
    print('3D initial-data RMS',rms,'orders',orders)
    assert np.all(abs(orders-2.)<.12)


if __name__ == '__main__':
    test_riemann()
    test_static()
    test_initial_convergence()
