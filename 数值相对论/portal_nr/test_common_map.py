"""CPU checks for the two-mouth atlas. No solver, checkpoint or GPU import."""
from decimal import Decimal as Dec, localcontext
import numpy as np
if __package__:
    from .common_map import jets
else:
    from common_map import jets


def _position(w,t,W,l,v):
    """Scalar position only, computed independently at high precision."""
    G = 1/(1-v*v).sqrt()
    if abs(w)>=l:
        return G*(t-v*(abs(w)-W)), G*(w-(1 if w>0 else -1)*v*t)
    x = w/l
    h = l-v*t
    c = l/h-1
    den = 1+c*(1-x**2)+(c*c+3*c/4)*(1-x**2)**2
    u = (x+x/den)/2
    P = (3+6*u*u-u**4)/8
    return G*(t-v*(l-W+h*(P-1))),G*h*u


def _difference(w,t,W,l,v):
    """Eighth-order central rules, including a tensor product for mixed jets."""
    with localcontext() as ctx:
        ctx.prec = 68
        w,t,W,l,v = (Dec.from_float(float(y)) for y in (w,t,W,l,v))
        step = min(l-v*t,abs(abs(w)-l))/10000
        p = {(i,j):_position(w+j*step,t+i*step,W,l,v)
             for i in range(-4,5) for j in range(-4,5)}
        d = np.arange(-4,5).tolist()
        first = dict(zip(d,(3,-32,168,-672,0,672,-168,32,-3)))
        second = dict(zip(d,(-9,128,-1008,8064,-14350,8064,-1008,128,-9)))
        j = np.empty((2,2))
        h = np.empty((2,2,2))
        for k in (0,1):
            for a in (0,1):
                def value(m):return p[m,0][k] if a==0 else p[0,m][k]
                j[k,a] = sum(first[m]*value(m) for m in d)/(840*step)
                h[k,a,a] = sum(second[m]*value(m) for m in d)/(5040*step**2)
            mixed = sum(first[m]*first[n]*p[m,n][k] for m in d for n in d)
            h[k,0,1] = h[k,1,0] = mixed/(840*step)**2
        return np.array(p[0,0],float),j,h


def audit():
    maxabs,maxscaled = np.zeros(3),np.zeros(3)
    l,W = 1.21,2.45
    w = l*np.array([-3.,-1.01,-.996,-.8,-.24,0.,.43,.88,.99,1.3])
    for v,f in ((0.,0.),(.4,0.),(.4,.38),(.73,.84),(.99,.99)):
        t = f*l/v if v else 2.
        target = list(zip(*(_difference(x,t,W,l,v) for x in w)))
        for j,(a,b) in enumerate(zip(jets(w,t,W,l,v),target)):
            d = abs(a-np.asarray(b))
            maxabs[j] = max(maxabs[j],np.max(d))
            maxscaled[j] = max(maxscaled[j],np.max(d/(1.+abs(np.asarray(b)))))
    return maxabs,maxscaled


def test_jets():
    absolute,scaled = audit()
    print('position/J/H peak absolute',absolute,'scaled',scaled)
    assert max(scaled)<2.e-11


def test_inertia_and_shoulders():
    W,l,v = 3.,1.7,.6
    values = np.array([-l,0.,l,2.*l])
    pos,J,H = jets(values,1.,W,l,0.)
    np.testing.assert_array_equal(pos[:,1],values)
    np.testing.assert_array_equal(J,np.broadcast_to(np.eye(2),J.shape))
    assert not H.any()
    for tau in (0.,l/(2*v),.97*l/v):
        a = np.array([-l,l])
        p,j,h = jets(a,tau,W,l,v)
        assert not h.any()
        G = 1./np.sqrt(1.-v*v)
        np.testing.assert_allclose(j[:,0,1],-G*v*np.sign(a))
        r,s,d = jets(np.nextafter(a,0.),tau,W,l,v)
        np.testing.assert_allclose(p,r,atol=4.e-14,rtol=1.e-14)
        np.testing.assert_allclose(j,s,atol=4.e-14,rtol=1.e-14)
        assert abs(d).max()<3.e-11
    for args in ((l/v,W,l,v),(-1.,W,l,v),(0.,W,l,1.),(0.,l,W,v)):
        with np.testing.assert_raises(ValueError):
            jets(values,*args)


def test_time_and_inverse_operator():
    # A manufactured homogeneous wave in (T,Z), evaluated through both
    # derivatives of the atlas. Omitting the connection terms fails this.
    w = np.linspace(-2.,2.,1201)
    for v in (.05,.4,.8,.995):
        for f in (0.,.72,.95):
            P,J,H = jets(w,f/v,1.6,1.,v)
            Q = np.linalg.inv(J)
            assert np.all(np.linalg.det(J)>0.)
            assert np.all(J[:,1,1]>=.5*(1.-f)-2.e-14)
            assert np.all(abs(J[:,0,1])<=v*J[:,1,1]+1.e-14)
            g = Q@np.diag([-1.,1.])@np.swapaxes(Q,1,2)
            assert np.all(g[:,0,0]<0.)
            for sign in (-1.,1.):
                phase = P[:,0]+sign*P[:,1]
                dphi = J[:,0]+sign*J[:,1]
                ddphi = H[:,0]+sign*H[:,1]
                df = np.cos(phase[:,None])*dphi
                ddf = np.cos(phase[:,None,None])*ddphi
                ddf -= np.sin(phase[:,None,None])*dphi[:,:,None]*dphi[:,None,:]
                cov = ddf-np.einsum('naI,nIbc,na->nbc',Q,H,df)
                terms = g*cov
                assert np.max(abs(terms.sum((1,2)))/(1.+abs(terms).sum((1,2)))) < 1.e-10


if __name__=='__main__':
    test_jets()
    test_inertia_and_shoulders()
    test_time_and_inverse_operator()
