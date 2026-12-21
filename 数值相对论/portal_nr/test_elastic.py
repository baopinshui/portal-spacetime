"""Direct differentiation of the original discretized material action.

The CPU check keeps the full sqrt(det B) term and uses dense inverses.
Complex-step variations give stress, momentum and edge derivatives. A
fourth-order central difference of momentum gives inertia and transport.
Run with offline-rim/.venv/Scripts/python.exe.
"""
import itertools
from pathlib import Path

import numpy as np
import geometry


D = 2*np.pi/.18
MX,MY,Z = 7,7,5
OX,OY = 3,3
NX,NY = MX+2*OX,MY+2*OY
GN,MN = NX*NY*Z,MX*MY*Z
PN = 2*MN
DX,DY,DZ = np.pi/(MX-1),np.pi/(MY-1),2*np.pi*D/Z
DS = np.array([DX,DY,DZ])
POINT = np.arange(PN)
PH,X,Y,K = np.unravel_index(POINT,(2,MX,MY,Z))
SIGN = 1.-2*PH
I,J = np.triu_indices(4)
H = 1.e-24


def coefficients():
    x,y = np.meshgrid((np.arange(MX)-(MX-1)/2)*DX,
                      (np.arange(MY)-(MY-1)/2)*DY,indexing='ij')
    c,z = np.cos(x),np.cos(y)
    b = np.pi/2-c
    p = 1+b*z/D
    j,t = c/b,c*z/(D*p)
    # Smooth, strictly positive test weight, including the four edges.
    w = .7+.3*c*z
    vol = b*p
    vol[[0,-1],:] *= .5
    vol[:,[0,-1]] *= .5
    return np.stack([b,p,-.5*(j+t),.5*(j*t-j),.5*(j*t-t),w,vol])


def sampled_field(U,m):
    x = (X-(MX-1)/2)*DX+m[0]
    y = (Y-(MY-1)/2)*DY+m[1]
    G,P = geometry.metric(x,y,D)
    grad = np.zeros((4,4,4,PN))
    grad[1:3] = P
    shift = m[:3]/DS[:,None]
    steps = np.rint(shift).astype(int)
    steps[2] = np.floor(shift[2]).astype(int)
    f = shift-steps
    center = np.array([X+OX,Y+OY,K])+steps
    weights = np.array([.5*(.5-f)**2,.75-f*f,.5*(.5+f)**2])
    dw = np.array([f-.5,-2*f,f+.5])/DS[None,:,None]
    out = np.zeros((5,10,PN))
    records = []
    t=f[2]
    az=np.array([-.5*t*(1-t)**2,1-2.5*t**2+1.5*t**3,
                 .5*t+2*t**2-1.5*t**3,-.5*t**2*(1-t)])
    da=np.array([-.5+2*t-1.5*t**2,-5*t+4.5*t**2,
                 .5+4*t-4.5*t**2,-t+1.5*t**2])/DZ
    for i,j,k in itertools.product(range(3),range(3),range(4)):
        a,b,c = center+np.array([i-1,j-1,k-1])[:,None]
        c %= Z
        q = U[:,a,b,c]
        u,v,r = weights[i,0],weights[j,1],az[k]
        out[0] += u*v*r*q[:10]
        out[1] += u*v*r*q[10:]
        out[2] += dw[i,0]*v*r*q[:10]
        out[3] += u*dw[j,1]*r*q[:10]
        out[4] += u*v*da[k]*q[:10]
        records.append(((a*NY+b)*Z+c,u*v*r))
    G[I,J] += out[0]
    G[J,I] = G[I,J]
    grad[:,I,J] += out[1:]
    grad[:,J,I] = grad[:,I,J]
    return G.transpose(2,0,1),grad.transpose(3,0,1,2),records


class Discrete:
    def __init__(self,coef):
        b,p,r0,r1,r2,self.w,self.vol = coef[:,X,Y]
        self.scale = np.stack((np.ones_like(b),b,p),axis=1)
        self.W = 2*np.stack((r0,r1,r2),axis=1)
        self.nb = np.empty((PN,2,3),int)
        for side,d in enumerate((-1,1)):
            self.nb[:,side,0] = np.where((X+d<0)|(X+d>=MX),-1,POINT+d*MY*Z)
            self.nb[:,side,1] = np.where((Y+d<0)|(Y+d>=MY),-1,POINT+d*Z)
            self.nb[:,side,2] = POINT-K+(K+d)%Z
        # Repeat the available term when an edge is missing. Then each
        # vertex has eight equally weighted direction triples.
        s = np.array(list(itertools.product((0,1),repeat=3)))
        self.pick = (POINT[:,None,None],s,np.arange(3))
        valid = self.nb[self.pick]>=0
        self.pick = (POINT[:,None,None],np.where(valid,s,1-s),np.arange(3))

    def edges(self,q):
        return np.moveaxis(q[:,self.nb]-q[:,:,None,None],0,-1) / (
            np.array([-1.,1.])[None,:,None,None]*DS[None,None,:,None])

    def action(self,g,v,edges):
        # L per reference coordinate volume, multiplied by nodal weight
        # and flipped by sigma in the equations for the negative solid.
        F = np.eye(3)+edges[self.pick].swapaxes(-1,-2)
        proj = np.concatenate((-v[:,:,None],np.broadcast_to(np.eye(3),(PN,3,3))),axis=2)
        labels = self.scale[:,None,:,None]*(np.linalg.inv(F)@proj[:,None])
        B = labels@np.linalg.inv(g)[:,None]@labels.swapaxes(-1,-2)
        pre = np.einsum('ni,nqii->nq',self.W,B)*.25
        strain = B-np.eye(3)
        U = SIGN[:,None]*pre + self.w[:,None]*(
            12*np.sqrt(np.linalg.det(B))+.75*np.einsum('nqij,nqji->nq',strain,strain))
        factor = self.vol*np.sqrt(-np.linalg.det(g))/self.scale.prod(axis=1)
        return -factor*(np.linalg.det(F)*U).mean(axis=1)

    def momentum(self,g,v,edges):
        return np.stack([self.action(g,v+1j*H*e,edges).imag/H for e in np.eye(3)],axis=1)

    def derivatives(self,g,v,edges):
        up = np.zeros_like(g)
        for i,j in zip(I,J):
            d = np.zeros((4,4),complex)
            d[i,j] = d[j,i] = 1j*H
            up[:,i,j] = up[:,j,i] = (2 if i==j else 1)*self.action(g+d,v,edges).imag/H
        flux = np.zeros_like(edges)
        for s,j,i in np.ndindex(2,3,3):
            d = np.zeros((2,3,3),complex)
            d[s,j,i] = 1j*H
            flux[:,s,j,i] = self.action(g,v,edges+d).imag/H
        return up,flux

    def force(self,flux,local):
        f = local.copy()
        for s,sign in enumerate((-1,1)):
            for j,h in enumerate(DS):
                ngb = self.nb[:,s,j]
                select = ngb>=0
                edge = flux[select,s,j]*sign/h
                f[select] -= edge
                np.add.at(f,ngb[select],edge)
        return f


def diff(f,h=.0006):
    return (8*(f(h)-f(-h))-(f(2*h)-f(-2*h)))/(12*h)


def expected(discrete,U,m,static=False):
    g,P,records = sampled_field(U,m)
    v = m[3:].T
    E = discrete.edges(m[:3])
    up,flux = discrete.derivatives(g,v,E)
    local = .5*np.einsum('nij,naij->na',up,P[:,1:])
    if static:
        return discrete.force(flux,local)
    Ed = discrete.edges(m[3:])
    Gd = P[:,0]+np.einsum('na,naij->nij',v,P[:,1:])
    local -= diff(lambda h:discrete.momentum(g+h*Gd,v,E+h*Ed))
    M = np.stack([diff(lambda h:discrete.momentum(g,v+h*e,E)) for e in np.eye(3)],axis=2)
    force = discrete.force(flux,local)
    stress = (g@up@g)[:,I,J]*SIGN[:,None]
    deposited = np.zeros((GN,10))
    for k,w in records:
        np.add.at(deposited,k,stress*w[:,None])
    return M,local,flux.swapaxes(2,3),force,stress,deposited


def test_solid_gpu():
    from solver import cp
    header = ''.join(f'#define {k} {globals()[k]}\n' for k in
                     'NX NY Z GN MX MY MN PN OX OY DX DY DZ'.split())
    code = header+geometry.cuda+Path(__file__).with_name('elastic.cu').read_text(encoding='utf-8')
    mod = cp.RawModule(code=code)
    solids,forces,deposit = (mod.get_function(k) for k in ('solids','forces','deposit'))
    coef = coefficients()
    discrete = Discrete(coef)
    rng = np.random.default_rng(8008)
    m = rng.normal(size=(6,PN))
    m[:3] *= .003
    m[3:] *= .018
    m[:3] += (DS*[.14,-.09,.59])[:,None]*SIGN
    U = rng.normal(scale=.007,size=(20,NX,NY,Z))
    buf = cp.empty((46,PN))
    heads = cp.empty(GN,cp.int32)
    nxt = cp.empty(PN,cp.int32)
    fail = cp.zeros(1,cp.int32)
    acc = cp.zeros_like(cp.asarray(m))
    rest = cp.zeros((3,PN//Z))
    out = cp.empty((10,GN))
    launch = ((PN+63)//64,)
    u0,m0 = np.zeros_like(U),np.zeros_like(m)
    for init,field,state in [(1,u0,m0),(0,U,m)]:
        cp.cuda.runtime.memset(heads.data.ptr,255,heads.nbytes)
        flow = cp.asarray(state)
        solids(launch,(64,),(cp.asarray(field),flow,buf,heads,nxt,cp.asarray(coef),fail,np.float64(D)))
        assert not fail.get()[0],fail.get()
        forces(launch,(64,),(flow,buf,acc,rest,np.float64(1.),np.float64(0.),np.int32(init)))
    deposit(((GN+63)//64,),(64,),(buf,heads,nxt,out,cp.empty((10,NX,NY)),np.int32(0)))
    host = buf.get().T
    ref_force = expected(discrete,u0,m0,static=True)
    M,local,flux,force,stress,deposited = expected(discrete,U,m)
    acceleration = (np.linalg.inv(M)@(force-ref_force)[:,:,None])[:,:,0]
    def check(name,gpu,cpu,tol):
        error = np.max(abs(gpu-cpu))
        print(name,'peak',np.max(abs(cpu)),'error',error,flush=True)
        assert error<tol,name
    check('mass',np.linalg.inv(host[:,21:30].reshape(PN,3,3)),M,2e-9)
    check('local',host[:,18:21],local,2e-9)
    check('flux',host[:,:18].reshape(PN,2,3,3),flux,1e-11)
    check('stress',host[:,30:40],stress,1e-11)
    check('deposition',out.get().T,deposited,1e-11)
    check('rest force',np.repeat(rest.get().T,Z,axis=0),ref_force,1e-11)
    check('acceleration',acc.get()[3:].T,acceleration,2e-9)


if __name__=='__main__':
    test_solid_gpu()
