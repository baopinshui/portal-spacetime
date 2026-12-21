"""Finite azimuthal particle domains for coarse-to-fine transfer.

The ring lattice already integrates a label over one angular cell. In
a Cartesian region a sample of that cell can land on a much smaller
mesh. Integrate the donor shape along the mapped angular tangent, and
use its exact transpose for *every* dynamical matter load. The vacuum GH
operator and the geometric chart maps are unchanged.
"""
from copy import copy
import numpy as np
from scipy.sparse import csr_matrix

if __package__:
    from . import impact_stationary_grid as sg
else:
    import impact_stationary_grid as sg


def footprint(op,sites,count):
    """Symmetric midpoint quadrature in donor lattice units.

    Never draw through an excision. Stop the angular stencil on both
    sides at its first missing pair and normalize on the connected
    interval. A constant and all affine functions keep their original
    values. Irregular corner stencils retain their connected weights.
    """
    if not len(op.dst) or not hasattr(op,'src') or op.src==0:return op
    donor=sites[op.src]
    shape=donor.xyz.shape[:3]
    grid=np.stack(np.unravel_index(op.idx,shape),axis=-1)
    center=(op.w[...,None]*grid).sum(1)
    step=op.J[:,1:,3]*(sites[0].dx/((count or 1)*donor.dx))
    return center,step


def _integrate(op,graph,count):
    geo=footprint(op,graph.sites,count)
    if geo is op:return op
    center,step=geo
    active=graph.active[op.src]
    if not count:
        if __package__:from .impact_stationary_line import integrate
        else:from impact_stationary_line import integrate
        obj=copy(op)
        obj.idx,obj.w=integrate(center,step,active)
        return obj
    valid=np.ones(len(center),bool)
    index=[op.idx]
    weights=[op.w]
    for k in range(1,count//2+1):
        pair=[sg.ex._nodes(center+j*step,active,False) for j in (-k,k)]
        for ok,_,_,_ in pair:valid&=ok
        if not valid.any():break
        for _,i,w,_ in pair:
            index.append(i)
            weights.append(w*valid[:,None])
    if len(index)==1:return op
    # Merge repeated vertices using the same sparse sum on every row.
    i=np.concatenate(index,axis=1)
    w=np.concatenate(weights,axis=1)
    w/=w.sum(1)[:,None]
    n,m=w.shape
    a=csr_matrix((w.ravel(),i.ravel(),np.arange(0,(n+1)*m,m)),shape=(n,active.size))
    a.sum_duplicates()
    a.eliminate_zeros()
    length=np.diff(a.indptr)
    loc=np.repeat(np.arange(n),length),np.arange(a.nnz)-np.repeat(a.indptr[:-1],length)
    obj=copy(op)
    obj.idx=np.broadcast_to(op.idx[:,:1],(n,length.max())).copy()
    obj.w=np.zeros_like(obj.idx,float)
    obj.idx[loc],obj.w[loc]=a.indices,a.data
    return obj


class Cloud:
    """Material-only stencil over the same active lattice as the GH graph."""
    def __init__(self,graph,count):
        if type(count) is not int or (count!=0 and (count<3 or count%2!=1)):
            raise ValueError('use 0 for exact integration or odd quadrature order >=3')
        self.base=graph
        self.window=None
        self.count=count
        self.graph=a=copy(graph)
        a.edges=list(graph.edges)
        a.edges[0]=[_integrate(op,graph,count) for op in graph.edges[0]]
        self._refresh()

    def _refresh(self):
        self.graph.inset=[_integrate(op,self.base,self.count) for op in self.base.inset]
        self.graph.deep=self.base.deep

    def support(self,x):
        if not len(x):return False
        if self.window is None:
            g=self.base.sites[0]
            edge=(.5*g.size-1)*g.dx
            if abs(x[:,:2]).max()>=edge-8*np.spacing(edge):
                self.extend()
        changed=(self.window or self.base).support(x)
        if self.graph.deep is not self.base.deep:
            self._refresh()
            return True
        return changed

    def extend(self,**saved):
        if __package__:from .impact_stationary_window import Window
        else:from impact_stationary_window import Window
        self.window=Window(self,**saved)

    def gather(self,arrays):
        a=self.graph
        out=arrays[0].copy()
        for mask,ops in ((a.targets[0],a.edges[0]),(a.deep,a.inset)):
            if not ops:continue
            receiver=np.empty((mask.sum(),4,4))
            for op in ops:
                if len(op.dst):receiver[op.dst]=op.single(arrays)
            out[mask]=receiver
        return self.window.gather(out,arrays) if self.window else out

    def distribute(self,stress):
        if self.window:return self.window.distribute(stress)
        return self.graph.distribute(stress)

