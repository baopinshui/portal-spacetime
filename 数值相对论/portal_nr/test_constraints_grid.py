"""Independent CPU checks of nonuniform constraints and exterior 1/r data."""
import json
import numpy as np

if __package__:
    from .constraints import _d1, _d2, _points, _regions, _weights, check
    from .geometry import L, metric
else:
    from constraints import _d1, _d2, _points, _regions, _weights, check
    from geometry import L, metric


def _info(x, y, d, nz):
    return dict(origin=[0.,float(x[0]),float(y[0]),0.],
                spacing=[.01,float(x[1]-x[0]),float(y[1]-y[0]),2*np.pi*d/nz],
                axes_xy=[x.tolist(),y.tolist()], D=d)


def test_irregular_quadratic():
    rng = np.random.default_rng(3124)
    x = np.cumsum(rng.uniform(.1,.4,size=20))
    i = np.arange(1,len(x)-1)
    f = .2+x*(-.7+.4*x)
    w = _weights(x,i)
    np.testing.assert_allclose(_d1(w,f[i-1],f[i],f[i+1]),-.7+.8*x[i],atol=3.e-14,rtol=0.)
    np.testing.assert_allclose(_d2(w,f[i-1],f[i],f[i+1]),.8,atol=3.e-13,rtol=0.)


def test_axes_validation_and_uniform_limit():
    x,y = np.linspace(-2.25,2.25,19),np.linspace(-1.75,1.75,15)
    info = _info(x,y,34.,7)
    rng = np.random.default_rng(5142)
    fields = rng.normal(0.,.001,(20,len(x),len(y),7))
    stress = rng.normal(0.,.01,fields[:10].shape)
    new = check(fields,stress,info)
    old = check(fields,stress,{k:v for k,v in info.items() if k!='axes_xy'})
    for key,value in old.items():
        if value is None:
            assert new[key] is None
        else:
            np.testing.assert_allclose(new[key],value,rtol=1.e-12,atol=2.e-14)
    for invalid in (x[1:],-x,np.ones_like(x),x*np.nan):
        with np.testing.assert_raises(ValueError):
            check(fields,stress,dict(info,axes_xy=[invalid,y]))


def test_regional_norms():
    # Reference surfaces lie on the grid. Extend only the vacuum and
    # check the interior RMS does not change under global dilution.
    d = 34.
    core = np.linspace(-L,L,15)
    results = []
    sampled = []
    for tail in (4,9):
        h = L/7
        outside = L+np.cumsum(h*1.09**np.arange(tail))
        x = np.r_[-outside[::-1],core,outside]
        y = x.copy()
        info = _info(x,y,d,6)
        f = np.zeros((20,len(x),len(y),6))
        t = np.zeros_like(f[:10])
        X,Y = x[:,None,None],y[None,:,None]
        b = L-np.cos(X)
        a = np.cos(X)/b
        z = np.cos(X)*np.cos(Y)/(d+b*np.cos(Y))
        t[0] = ((abs(X)<=L)&(abs(Y)<=L))*(-a-z+a*z)
        clean = check(f,t,info)
        assert clean['constraint_max']<1.e-13 and clean['gauge_max']<1.e-13
        region = _regions(x,y)
        assert (region==0).sum()==9**2
        assert (region==1).sum()==19**2-9**2
        mid = len(x)//2
        t[1,mid,mid,2] = 1.
        t[2,mid,mid+7,2] = 2.
        t[3,mid,mid+10,2] = 3.
        result = check(f,t,info)
        json.dumps(result,allow_nan=False)
        for k,name in enumerate(('core','interface','vacuum')):
            n = result[name+'_samples']
            assert n==6*(region[1:-1,1:-1]==k).sum()
            np.testing.assert_allclose(result['constraint_'+name+'_rms'],(k+1)/np.sqrt(n))
            assert result['constraint_'+name+'_max']==k+1
        results.append(result)
        sampled.append(check(f,t,info,stride=2))
    assert results[1]['constraint_rms']<results[0]['constraint_rms']
    for name in ('core','interface'):
        assert results[0]['constraint_'+name+'_rms']==results[1]['constraint_'+name+'_rms']
        assert sampled[0][name+'_samples']==sampled[1][name+'_samples']
        assert sampled[0]['constraint_'+name+'_rms']==sampled[1]['constraint_'+name+'_rms']


def _schwarzschild(n):
    """Exact static Schwarzschild exterior in horizon-penetrating coordinates.

    Entire test patch lies beyond the positive-x seam. Choose a displaced
    center in the flat exterior to excite all three directions, including
    mixed spatial Hessian entries and nonzero shift. In Euclidean cylindrical
    coordinates (R,Z,phi), R=D+x*cos(y), Z=x*sin(y), phi=z/D.
    """
    D,M = 8.,.23
    nz = n*6
    s = np.linspace(0.,1.,n+1)
    x = 2.5+3*s+1.5*s*s
    y = -1.24+2*s+.5*s*s
    info = _info(x,y,D,nz)
    phi = np.arange(nz)*(2*np.pi/nz)
    X,Y = x[:,None,None],y[None,:,None]
    R,Z = D+X*np.cos(Y),X*np.sin(Y)
    R0,Z0 = D-.5,-.75
    r = np.sqrt((R-R0)**2+(Z-Z0)**2+4*R*R0*np.sin(phi*.5)**2)
    q = R-R0*np.cos(phi)
    k = (np.ones_like(r), (q*np.cos(Y)+(Z-Z0)*np.sin(Y))/r,
         X*(-q*np.sin(Y)+(Z-Z0)*np.cos(Y))/r, R*R0*np.sin(phi)/(D*r))
    frame = np.zeros((20,*r.shape))
    for m,(i,j) in enumerate(zip(*np.triu_indices(4))):
        frame[m] = (2*M/r)*k[i]*k[j]
    stress = np.zeros_like(frame[:10])
    stride = n//12
    report = check(frame,stress,info,stride=stride)
    assert report['core_samples']==0 and report['constraint_core_rms'] is None
    np.testing.assert_allclose(report['constraint_vacuum_rms'], report['constraint_rms'],rtol=2.e-14)
    # C^mu = 2M k^mu / r^2 follows from the unchanged volume element
    # and the Euclidean divergence of the outgoing unit radial vector.
    a,b,c = (u.ravel() for u in np.meshgrid(np.arange(stride,n,stride),
                np.arange(stride,n,stride),np.arange(0,nz,2*stride),indexing='ij'))
    _,dx,dy,dz = info['spacing']
    bg,dg = metric(x[:,None],y[None,:],D)
    err = _points(frame,stress,dx,dy,dz,x,y,D,bg,dg,a,b,c,variable=True)
    kup = np.array([-k[0][a,b,c],k[1][a,b,c],k[2][a,b,c]/x[a]**2,
                    k[3][a,b,c]/(R[a,b,0]/D)**2])
    err[:4] -= 2*M* kup/r[a,b,c]**2
    return np.sqrt(np.mean(err.reshape(2,4,-1)**2,axis=(1,2)))


def test_schwarzschild_convergence():
    errors = np.array([_schwarzschild(n) for n in (12,24,48)])
    orders = np.log2(errors[:-1]/errors[1:])
    print('Kerr-Schild 1/r exterior, gauge and Einstein errors',errors,'orders',orders)
    assert np.all(abs(orders[-1]-2.) < .16)


if __name__=='__main__':
    test_irregular_quadratic()
    test_axes_validation_and_uniform_limit()
    test_regional_norms()
    test_schwarzschild_convergence()
