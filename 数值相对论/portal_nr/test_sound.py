"""Bulk characteristics of the signed solids, independent of the evolution.

Differentiate the unsimplified covariant potential along a rank-one wave.
Compare the production CUDA certificate with dense symmetric eigensolves.
"""
from pathlib import Path

import numpy as np


I = np.eye(3)
ETA = np.diag([-1.,1.,1.,1.])


def rotations(rng, count):
    q = np.linalg.qr(rng.normal(size=(count,3,3)))[0]
    q[:,:,2] *= np.linalg.det(q)[:,None]
    return q


def hessian(labels, inverse, wave, rho, w):
    """D²_a U(labels + a ⊗ wave), complex-step gradient and real FD4."""
    def potential(a):
        f = labels + np.outer(a,wave)
        b = f @ inverse @ f.T
        return (.5*rho @ np.diag(b) + .75*w*np.trace((b-I)@(b-I))
                + 12*w*np.sqrt(np.linalg.det(b)))

    def grad(a):
        return np.array([potential(a+1j*1.e-22*e).imag/1.e-22 for e in I])

    def column(d):
        return (8*(grad(d)-grad(-d))-(grad(2*d)-grad(-2*d)))/12.

    h = .0003
    return np.stack([column(h*e) for e in I],axis=1)/h


def test_rest_frame_hessian():
    rng = np.random.default_rng(8304)
    error = 0.
    for j,rot in enumerate(rotations(rng,24)):
        f = rot @ np.diag(rng.uniform(.65,1.45,3)) @ rotations(rng,1)[0]
        b = f @ f.T
        w = rng.uniform(.03,1.)
        rho = (-1.)**j*w*np.array([-.84,-.71,.009])
        m = np.diag(rho) + 3*w*(b-I)
        k = m + 12*w*np.sqrt(np.linalg.det(b))*np.linalg.inv(b)

        # Repeat the rest-frame calculation in mixed spacetime coordinates.
        coframe = np.eye(4)
        if j%4 >= 2:
            coframe += .08*rng.normal(size=(4,4))
        g = coframe.T @ ETA @ coframe
        labels = np.column_stack((np.zeros(3),f)) @ coframe
        c = labels[:,1:]
        flow = np.r_[1.,np.linalg.solve(c,-labels[:,0])]
        density = np.sqrt(-(flow@g@flow)/-np.linalg.det(g))*np.linalg.det(c)
        np.testing.assert_allclose(density,np.sqrt(np.linalg.det(b)),rtol=3.e-14)

        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        for omega,d in [(1.,np.zeros(3)),(0.,n),(.83,n)]:
            y = f@d
            acoustic = (d@d)*m + 3*w*((y@y)*I + np.outer(y,y))
            wave = np.r_[omega,d] @ coframe
            actual = hessian(labels,np.linalg.inv(g),wave,rho,w)
            error = max(error,np.max(abs(actual-(acoustic-omega**2*k)))/w)
    print('peak Hessian error / w',error)
    assert error < 2.e-9


PROBE = r"""
extern "C" __global__ void probe(const M3* b,const M3* m,const double* w,
                                 const double* density,int* status,int count){
  int i=blockIdx.x*blockDim.x+threadIdx.x;
  if(i<count)status[i]=soundcheck(b[i],m[i],w[i],density[i]);
}
"""


def test_sound_cuda():
    from solver import Config,Mesh,cp,geometry,materials
    mesh = Mesh(Config(sx=12,sy=12,nz=6,mode=0,pad=1.))
    source = Path(__file__).with_name('elastic.cu').read_text(encoding='utf8')
    code = mesh.header + geometry.cuda + source + PROBE
    probe = cp.RawModule(code=code,options=('--std=c++17','-DCHECK_SOUND')).get_function('probe')

    def run(b,rho,w):
        m = 3*w[:,None,None]*(b-I) + rho[:,:,None]*I
        density = np.sqrt(np.linalg.det(b))
        arrays = tuple(cp.asarray(np.ascontiguousarray(x,dtype=np.float64))
                       for x in (b,m,w,density))
        status = cp.asarray(np.full(len(b),-1,dtype=np.int32))
        probe(((len(b)+63)//64,),(64,),(*arrays,status,np.int32(len(b))))
        return status.get(),m

    # Triple and double roots, exact luminal and zero acoustic thresholds,
    # lost rank, and a nominally positive determinant with wrong signature.
    diagonal = [[1,1,1],[1,1,1],[4,4,4],[.5,.5,.5],[.75,.75,1],
                [1,1,0],[0,0,0],[-1,-1,1],[.6,.6,.6],[.6,.6,.6]]
    rho = np.zeros((len(diagonal),3))
    rho[[0,8],0] = -.85
    rho[[1,9],0] = .85
    result,_ = run(np.array(diagonal)[:,:,None]*I,rho,np.ones(len(rho)))
    np.testing.assert_array_equal(result,[0,0,11,12,0,11,11,12,12,0])

    # Almost repeated smallest roots. For propagation e2, polarization e1,
    # A_11/w = -.6 delta. A rounded cubic root alone can miss this sign.
    delta = np.logspace(-12,-7,256)
    values = np.column_stack((.64+.4*delta,.64-.6*delta,np.full(len(delta),.98)))
    rho = np.tile([-.84,-.71,.009],(len(delta),1))
    status,_ = run(values[:,:,None]*I,rho,np.ones(len(delta)))
    np.testing.assert_array_equal(status,12)

    # Rotate both nearly degenerate planes. The first family has a negative
    # transverse mode. In the second, the fastest mode exceeds light speed.
    q = rotations(np.random.default_rng(580),len(delta))
    for spectrum,offset,expected in (
        (values,-.84,12),
        (np.column_stack((1.6+delta,1.6-delta,np.full(len(delta),.64))),0.,11)
    ):
        b = (q*spectrum[:,None,:]) @ q.swapaxes(1,2)
        b = .5*(b+b.swapaxes(1,2))
        status,_ = run(b,np.full_like(values,offset),np.ones(len(delta)))
        np.testing.assert_array_equal(status,expected)

    rng = np.random.default_rng(301)
    count = 8192
    q = rotations(rng,count)
    values = rng.uniform(.33,1.65,(count,3))
    values[::4,1] = values[::4,0]
    values[1::4,1] = values[1::4,0]+1.e-10
    values[2::4,1:] = values[2::4,:1]
    b = (q*values[:,None,:]) @ q.swapaxes(1,2)
    b = .5*(b+b.swapaxes(1,2))
    coeff = materials(mesh.rx,mesh.ry,mesh.D,mesh.dx,mesh.dy)[2:6].reshape(4,-1).T
    sample = coeff[rng.integers(len(coeff),size=count)]
    for sign in (1,-1):
        w = sample[:,3]
        status,m = run(b,sign*sample[:,:3],w)
        eig = np.linalg.eigvalsh(b)
        light = 12*np.sqrt(eig.prod(axis=1))/eig[:,2] - 6*eig[:,2]
        sound = np.linalg.eigvalsh(m)[:,0]/w + 3*eig[:,0]
        expected = np.where(light<=0.,11,np.where(sound<=0.,12,0))
        np.testing.assert_array_equal(status,expected)
        counts = {flag:int(np.sum(status==flag)) for flag in (0,11,12)}
        print('phase',sign,'counts',counts)
        assert min(counts.values())>0


if __name__=='__main__':
    test_rest_frame_hessian()
    test_sound_cuda()
