"""D4 adaptation of offline-rim/steel_multigrid.py for the alternating tetrahedra.
Three block-Jacobi sweeps on each side of a geometric V cycle. In place of
constant Cartesian stencils use the deformed, damaged elastic tangent on the
wedge. Only the preconditioner uses single precision; all physics uses FP64.
"""
import numpy as np
from solver import cp,csr

def parents(ids,n):
    # Every fine node bisects an edge (or coincides with one corner) of the
    # alternately reflected Freudenthal coarse triangulation.
    w=n//2+1
    p=np.asarray(np.unravel_index(ids,(n+1,)*3)).T
    lo=p//2
    ij=np.stack((lo+((lo&1)&p),lo+(((lo+1)&1)&p)),axis=1)
    if not np.all((ij[:,:,0]>=ij[:,:,1])&(ij[:,:,1]>=n//4)):raise ValueError('D4 transfer')
    flat=(ij[:,:,0]*w+ij[:,:,1])*w+ij[:,:,2]
    reps,link=np.unique(flat,return_inverse=True)
    return reps.astype('i4'),link.reshape(-1,2).astype('i4')

class Level:
    def __init__(self,owner,n,reps,mass,edges):
        self.owner=owner
        self.N=N=len(reps)
        self.n=n
        self.mass=cp.asarray(mass)
        self.reps=cp.asarray(reps)
        idx,offsets=np.unique(edges.ravel(),return_inverse=True)
        self.indices=cp.asarray(offsets.reshape(edges.shape).astype('i4'))
        self.ptr=cp.asarray(np.r_[0,np.cumsum(np.bincount(idx//N,minlength=N))].astype('i4'))
        self.col=cp.asarray((idx%N).astype('i4'))
        self.K=cp.empty((len(idx),9),'d')
        self.rows=cp.empty(self.K.shape,'f')
        self.inv=cp.empty((N,9),'f')
        self.rhs,self.x,self.tmp=[cp.empty(3*N,'f') for _ in range(3)]
        self.coarse=None
        if n>=8 and n%4==0:
            cr,p=parents(reps,n)
            self.parent=cp.asarray(p)
            ptr,fine=csr(p.ravel(),np.repeat(np.arange(N),2),len(cr))
            self.rptr,self.fine=cp.asarray(ptr),cp.asarray(fine)
            cmass=np.bincount(p.ravel(),weights=np.repeat(.5*mass,2))
            links=p[idx//N,:,None]*len(cr)+p[idx%N,None,:]
            self.coarse=Level(owner,n//2,cr,cmass,links.reshape(-1,4))
    def assemble(self):
        if self.coarse:
            c=self.coarse
            c.K.fill(0)
            self.owner.call('coarsen',self.K.size,np.int32(self.K.size),self.K,c.indices,c.K)
            c.assemble()
    def shift(self,kappa):
        self.owner.call('invertBlocks',self.N,np.int32(self.N),np.int32(self.n),self.reps,self.ptr,self.col,
                        self.K,self.mass,np.float64(kappa),self.rows,self.inv)
        if self.coarse:self.coarse.shift(kappa)
    def short_solve(self,sweeps):
        # During contact substeps M dominates kappa K. Apply the fine-grid
        # block solve first, with the same nonlinear residual test as a V cycle.
        x,tmp=self.x,self.tmp
        x.fill(0)
        for _ in range(sweeps):
            self.owner.call('relax',self.N,np.int32(self.N),np.int32(self.n),self.reps,
                 self.ptr,self.col,self.rows,self.inv,self.rhs,x,tmp,np.int32(2))
            x,tmp=tmp,x
        return x
    def cycle(self):
        call=self.owner.call
        x,tmp=self.x,self.tmp
        x.fill(0)
        def sweep(resid=0):
            call('relax',self.N,np.int32(self.N),np.int32(self.n),self.reps,self.ptr,self.col,
                 self.rows,self.inv,self.rhs,x,tmp,np.int32(resid))
        for _ in range(3):
            sweep();x,tmp=tmp,x
        if self.coarse:
            c=self.coarse
            sweep(1)
            call('restrictRows',c.N,np.int32(c.N),self.rptr,self.fine,tmp,c.rhs)
            c.cycle()
            call('prolongRows',self.N,np.int32(self.N),self.parent,c.x,x)
        else:
            for _ in range(12):
                sweep();x,tmp=tmp,x
        for _ in range(3):
            sweep();x,tmp=tmp,x
        assert x is self.x

class Hierarchy:
    def __init__(self,owner):
        self.owner=owner
        edges=owner.cells[:,:,None]*owner.nn+owner.cells[:,None,:]
        self.top=Level(owner,owner.n,owner.reps,owner.mass,edges)
        self.kappa=None
        self.last=-1.
        self.graph=None
    def update(self,kappa,rebuild=False):
        s=self.owner
        if rebuild or self.last<0:
            self.top.K.fill(0)
            s.call('elasticRows',s.nt,s.a['q'],s.ids,s.a['state'],s.mat,self.top.indices,self.top.K)
            self.top.assemble()
            self.last=s.time
            self.kappa=None
        if kappa!=self.kappa:
            self.top.shift(kappa)
            self.kappa=kappa
    def cycle(self):
        stream=cp.cuda.get_current_stream()
        if self.graph is None:
            stream.begin_capture()
            self.top.cycle()
            self.graph=stream.end_capture()
        self.graph.launch(stream)
        return self.top.x
