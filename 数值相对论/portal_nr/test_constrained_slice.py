"""Independent invariants and local derivative checks for the York slice."""
from pathlib import Path
import json

import numpy as np
import pytest
import scipy.sparse.linalg as sla

import constrained_slice as cs
import projection_residual as pr


def sample(scale=.0003):
    rng = np.random.default_rng(231467)
    x = np.array([-.8,-.62,-.45,-.26,-.06,.08,.15,.22,.32,.52,.76])
    y = np.array([-.95,-.78,-.53,-.30,-.14,-.07,0.,.07,.24,.40,.63,.81])
    shape = (len(x),len(y),7)
    f = dict(D=10.,axes_xy=[x.tolist(),y.tolist()],spacing=[.001,.14,.14,.5])
    active = np.zeros(shape,bool)
    active[4:-4,4:-4,1:] = True
    U = scale*rng.normal(size=(20,*shape))
    T = scale*rng.normal(size=(10,*shape))
    L = np.pi/2
    X,Y = np.cos(x[:,None]),np.cos(y[None,:])
    b = L-X
    j,t = X/b,X*Y/(f['D']+b*Y)
    T[0] += (j*t-j-t)[...,None]
    return f,U,T,active


@pytest.mark.parametrize('mode',['york','trace','minimum'])
def test_nonlinear_derivative(mode):
    f,U,T,active = sample(.004)
    rng = np.random.default_rng(331220)
    U[1:4] += np.array([.25,-.09,.12])[:,None,None,None]
    S = cs._Slice(U,f,active,mode)
    x = np.zeros(S.n+6*len(S.ids) if mode=='minimum' else (S.n,4))
    def derivative(x):
        F,e,z,d = S.chart(x)
        return S.linearize(F,T,e,z,d)
    derivative(x)
    def residual(x):
        R,C = pr.collar(S.chart(x)[0],T,f)
        return S.W@R[:,active].T.ravel()
    weights = np.array([.01,.00003,.00003,.00003])
    if mode=='minimum':weights=.0003
    x = weights*rng.normal(size=x.shape)
    v = weights*rng.normal(size=x.shape)
    step = 1.e-4
    dd = (residual(x+step*v)-residual(x-step*v))/(2*step)
    actual = derivative(x)@v.ravel()
    assert np.linalg.norm(actual-dd)/np.linalg.norm(dd)<1.e-8


def test_intrinsic_extrinsic_invariants():
    f,U,T,active = sample()
    initial = U.copy()
    Y,r = cs.solve(U,T,f,active=active,tol=1.e-9)
    json.dumps(r,allow_nan=False)
    assert r['converged'] and r['iterations']>=2
    np.testing.assert_array_equal(initial,U)
    a = cs._Slice(U,f,active,'york')
    b = cs._Slice(Y,f,active,'york')
    np.testing.assert_allclose(a.a2,b.a2,atol=2.e-15)
    scale = b.h[:,0]/a.h[:,0]
    np.testing.assert_allclose(b.pol,a.pol*scale[:,None],atol=2.e-15)
    np.testing.assert_allclose(a.mean*scale[:,None],b.mean,atol=1.e-13)
    np.testing.assert_array_equal(U[:10,~active],Y[:10,~active])
    np.testing.assert_array_equal(U[14:,~a.support],Y[14:,~a.support])
    R,C = pr.collar(U,T,f)
    post,C1 = pr.collar(Y,T,f)
    np.testing.assert_allclose(C,C1,atol=1.e-13)
    assert np.linalg.norm(post[:,active])<1.e-8*np.linalg.norm(R[:,active])
    # Explicitly manufacture a divergence-free trace-free velocity. The
    # reference orthonormal inner product with the solved correction vanishes.
    _,V = a.derivative(U,T,np.ones(len(a.ids)))
    A = V[a.idx[:,1:].ravel()]
    a.linearize(U,T,np.ones(len(a.ids)),np.ones(len(a.ids)),np.zeros_like(a.v0))
    rng = np.random.default_rng(416)
    Q = cs._blocks(a.vbasis@cs._TF)@rng.normal(size=a.v0.size)
    Q -= a.L@sla.spsolve(A@a.L,A@Q)
    assert np.linalg.norm(A@Q)<1.e-10
    diff = b.shear*np.sqrt(scale[:,None])-a.shear
    def normal(v):
        return np.linalg.solve(a.vbasis,v.reshape(-1,6,1)).ravel()
    assert abs(np.dot(normal(Q),normal(diff)))<1.e-11


def test_matter_redeposition_and_budget():
    f,U,T,active = sample()
    seen = []
    def feedback(Y):
        seen.append(True)
        return T+.1*(Y[:10]-U[:10])
    Y,r = cs.solve(U,T,f,active=active,tol=1.e-7,redeposit=feedback)
    assert r['converged'] and len(seen)==r['iterations']
    post = pr.collar(Y,feedback(Y),f)[0]
    np.testing.assert_allclose(r['history'][-1]['active_rms'],
                               np.linalg.norm(post[:,active])/np.sqrt(active.sum()))
    _,s = cs.solve(U,T,f,active=active,tol=1.e-12,max_newton=1)
    assert not s['converged']
    with pytest.raises(ValueError):cs.solve(U,T,f,active=np.ones(U.shape[1:],bool))


def test_static_and_two_dimensional_mask():
    f,U,T,active = sample(0.)
    Y,r = cs.solve(U,T,f,active=active.any(2))
    assert abs(Y).max()<1.e-13
    assert r['final']<1.e-12


def _case(folder,j,n,mode):
    """Read a CPU snapshot made outside this script. Write no checkpoints."""
    with np.load(folder/f'case{j}.npz') as z:
        f = json.loads(str(z['info']))
        xy = []
        for a in f['axes_xy']:
            start = int(np.argmin(abs(np.asarray(a))))-n//2-4
            xy.append(slice(start,start+n+8))
        f['axes_xy'] = [a[s] for a,s in zip(f['axes_xy'],xy)]
        U,T = [np.ascontiguousarray(z[k][:,xy[0],xy[1]]) for k in ('U','T')]
    active = np.zeros(U.shape[1:3],bool)
    active[4:-4,4:-4] = True
    Y,r = cs.solve(U,T,f,active=active,mode=mode)
    R,C = pr.collar(Y,T,f)
    r.update(step=j,size=n,gauge_change=float(abs(C-pr.collar(U,T,f)[1]).max()))
    print(json.dumps(r,allow_nan=False),flush=True)


if __name__=='__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('steps',nargs='+',type=int)
    p.add_argument('--size',type=int,default=12)
    p.add_argument('--mode',default='york')
    a = p.parse_args()
    for step in a.steps:_case(a.folder,step,a.size,a.mode)
