"""Reference chart checks. Optional --cuda compares device and host tables."""
import sys

import numpy as np

from geometry import L, _flat, cuda, metric


D = 2*np.pi/.18


def _sample():
    rng = np.random.default_rng(5104)
    x,y = rng.uniform(-5.,5.,(2,4000))
    k = np.minimum(abs(abs(x)-L),abs(abs(y)-L))>.005
    return x[k],y[k]


def _d(f,x,y,i,h=1e-4):
    dx,dy = (h,0.) if i==0 else (0.,h)
    p = lambda n: f(x+n*dx,y+n*dy)
    return (8*(p(1)-p(-1))-(p(2)-p(-2)))/(12*h)


def test_derivatives():
    x,y = _sample()
    g,P = metric(x,y,D)
    assert metric(0.,0.,D)[0].shape==(4,4)
    assert metric(x[None,:],y[:10,None],D)[1].shape==(2,4,4,10,x.size)
    err = np.max(abs(P-np.stack([_d(lambda a,b: metric(a,b,D)[0],x,y,i)
                                 for i in (0,1)])))
    print('max derivative error',err)
    assert err<1e-8

    # Independent pullback of the two Euclidean coordinates on the flat faces.
    k = np.abs(y)>L
    def embed(x,y):
        t = np.abs(y)-L
        g = t/np.sqrt(1+4*t*t)
        b = np.where(abs(x)>L,abs(x),L-np.cos(x))
        delta = abs(x)-L
        H = np.where(delta>0,x-np.sign(x)*L/2/(1/delta**2+1/t**2),b*np.sin(x))
        return np.stack((x-H*g*g/2,t+(b-1)*g))
    dx,dy = [_d(embed,x[k],y[k],i) for i in (0,1)]
    jac = np.stack((dx,dy))
    err = np.max(abs(g[1:3,1:3][:,:,k]-np.einsum('ian,jan->ijn',jac,jac)))
    print('max Euclidean pullback error',err)
    assert err<1e-8


def test_vacuum_and_interior_ricci():
    x,y = _sample()
    def connection(x,y):
        g,P = metric(x,y,D)
        inv = np.linalg.inv(g.transpose(2,0,1)[:,1:,1:])
        d = np.zeros((3,3,3,x.size))
        d[:2] = P[:,1:,1:]
        low = .5*(d.transpose(1,0,2,3)+d.transpose(1,2,0,3)-d)
        return np.einsum('nij,jkln->ikln',inv,low)
    C = connection(x,y)
    dC = np.zeros((3,*C.shape))
    for i in range(2):
        dC[i] = _d(connection,x,y,i)
    ric = (np.einsum('kkijn->ijn',dC)-np.einsum('jkkin->ijn',dC)
           +np.einsum('kkln,lijn->ijn',C,C)-np.einsum('kjln,lkin->ijn',C,C))
    c,z = np.cos(x),np.cos(y)
    b = L-c
    p = 1+b*z/D
    J,T = c/b,c*z/(D*p)
    expected = np.zeros_like(ric)
    expected[0,0],expected[1,1],expected[2,2] = -J-T,b*b*(-J+J*T),p*p*(-T+J*T)
    collar = (abs(x)>L)|(abs(y)>L)
    expected[:,:,collar] = 0.
    err = abs(ric-expected)
    print('max Ricci error, rim and vacuum',np.max(err[:,:,~collar]),np.max(err[:,:,collar]))
    assert np.max(err)<1e-8


def test_seams():
    other = np.r_[np.linspace(-5.,5.,2001),-L,L]
    eg = ep = 0.
    for i in (0,1):
        for sign in (-1.,1.):
            e = np.full_like(other,sign*L)
            at = lambda x: metric(x,other,D) if i==0 else metric(other,x,D)
            g,p = at(e)
            for bias in (-np.inf,np.inf):
                h,q = at(np.nextafter(e,bias))
                eg,ep = max(eg,np.max(abs(g-h))),max(ep,np.max(abs(p-q)))
    print('max seam jump at adjacent floats, g and dg',eg,ep)
    assert max(eg,ep)<1e-12


def test_chart():
    x = np.linspace(-5.,5.,1001)[:,None]
    t = np.linspace(0.,5.-L,501)[None,1:]
    b = np.where(abs(x)>L,abs(x),L-np.cos(x))
    bx = np.where(abs(x)>L,np.sign(x),np.sin(x))
    bxx = np.where(abs(x)>L,0.,np.cos(x))
    a,ax,at,_,_,_,r,rx,rt,*_ = _flat(x,t,b,bx,bxx)
    jac = ax*rt-at*rx
    print('minimum J and minimum radius ratio',jac.min(),1-r.max()/D)
    assert jac.min()>.47 and r.max()<D and rt.min()>0.
    assert np.all(np.sign(a)==np.sign(x))
    try:
        metric(1.,L+40.,D)
    except ValueError:
        pass
    else:
        raise AssertionError('rotation axis not rejected')


def device_check():
    from solver import cp
    kernel = cp.RawKernel(cuda+r"""
    extern "C" __global__ void check(int N,double D,const double* x,const double* y,double* out) {
        int i=blockIdx.x*blockDim.x+threadIdx.x;
        if(i>=N) return;
        double G[4][4]={}, P[2][4][4]={};
        reference(x[i],y[i],D,G,P);
        for(int j=0;j<16;j++){
            out[j*N+i]=G[j/4][j%4];
            out[(16+j)*N+i]=P[0][j/4][j%4];
            out[(32+j)*N+i]=P[1][j/4][j%4];
        }
    }
    """,'check')
    x,y = _sample()
    line = np.array([-5.,-L,0.,L,5.,np.nextafter(L,np.inf)])
    x,y = np.r_[x,np.repeat(line,line.size)],np.r_[y,np.tile(line,line.size)]
    n = x.size
    result = cp.empty((48,n),dtype=cp.float64)
    kernel(((n+63)//64,),(64,),(np.int32(n),np.float64(D),cp.asarray(x),cp.asarray(y),result))
    g,p = metric(x,y,D)
    err = abs(result.get()-np.vstack((g.reshape(16,n),p.reshape(32,n))))
    print('max CUDA vs NumPy error',err.max())
    assert err.max()<1e-12


if __name__=='__main__':
    test_derivatives()
    test_vacuum_and_interior_ricci()
    test_seams()
    test_chart()
    if '--cuda' in sys.argv:
        device_check()
