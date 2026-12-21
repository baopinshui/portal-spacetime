"""Certify separation of the actual bilinear faces behind native chord hits.

Only diagnostic. Keep every unresolved hit, including ambiguous seam
lifts and exhausted subdivisions. Never move a node or apply an impulse.
"""
import numpy as np
from numba import njit
if __package__:
    from . import impact_elastic_trace as trace
else:
    import impact_elastic_trace as trace


@njit(cache=not __package__)
def _hits(x,faces,lines,links):
    hits=[(0,0,0,0,0,0.) for _ in range(0)]
    trace._cross_depth(x,faces,lines,0,0,links,hits)
    return hits


def _patch(indices,nz,rows):
    """The four Bernstein coefficients, ordered 00, 01, 10, 11.

    An actual grid edge is a degree-one curve, represented by a
    degenerate patch. A diagonal is replaced by its whole parent face.
    """
    def span(values,n):
        a=min(values)
        b=max(values)
        if b-a<=1:return a,b
        if a==0 and b==n-1:return b,a
        raise ValueError('not a local surface feature')
    i,j=span([v//nz for v in indices],rows)
    k,l=span([v%nz for v in indices],nz)
    return [i*nz+k,i*nz+l,j*nz+k,j*nz+l]


_E0=np.array([0,0,0,1,1,2])
_E1=np.array([1,2,3,2,3,3])


def _split(q):
    """Exact midpoint de Casteljau subdivision, batched over faces."""
    a,b,c,d=q.transpose(1,0,2)
    u,v,w,z=.5*(a+b),.5*(c+d),.5*(a+c),.5*(b+d)
    m=.5*(u+v)
    return np.stack((a,u,w,m, u,b,m,z, w,m,c,v, m,z,v,d),1).reshape(-1,4,3)


def separation(a,b,levels=5):
    """A positive lower distance bound certifies disjoint curved patches.

    Each patch lies inside the convex hull of its four corners. A strict
    projection gap separates those hulls. Split only inconclusive pairs.
    """
    a,b=np.asarray(a,float)[None],np.asarray(b,float)[None]
    scale=max(1.,abs(a).max(),abs(b).max())
    eps=512.*np.finfo(float).eps*scale
    best=np.inf
    for level in range(levels+1):
        gap=np.maximum(a.min(1)-b.max(1),b.min(1)-a.max(1)).max(1)
        near=gap<=eps
        if (~near).any():best=min(best,gap[~near].min())
        if not near.any():return float(best-eps)
        a,b=a[near],b[near]
        # All edge-cross-edge and face normals of the two tetrahedra.
        ea,eb=(q[:,_E1]-q[:,_E0] for q in (a,b))
        axes=np.cross(ea[:,:,None],eb[:,None,:]).reshape(len(a),36,3)
        normals=[np.cross(e[:,[0,0,1,3]],e[:,[1,2,2,4]]) for e in (ea,eb)]
        axes=np.concatenate([axes,*normals],axis=1)
        length=np.linalg.norm(axes,axis=2)
        axes/=np.where(length>0.,length,1.)[...,None]
        left,right=axes@a.swapaxes(1,2),axes@b.swapaxes(1,2)
        gap=np.maximum(left.min(2)-right.max(2),right.min(2)-left.max(2)).max(1)
        near=gap<=eps
        if (~near).any():best=min(best,gap[~near].min())
        if not near.any():return float(best-eps)
        if level==levels or near.sum()>128:return 0.
        a=np.repeat(_split(a[near]),4,axis=0)
        b=np.tile(_split(b[near]).reshape(-1,4,4,3),(1,4,1,1)).reshape(-1,4,3)


def check(x,faces,lines,links,nz,seam,raw,records=None):
    """Audit only reported native edge/triangle intersections."""
    hits=_hits(x,faces,lines,links)
    if not hits or max(q[-1] for q in hits)<raw*(1.-1.e-9):return raw
    peak=0.
    rows=len(x)//nz
    for i,j,k,l,m,d in hits:
        A=_patch((i,j),nz,rows)
        B=_patch((k,l,m),nz,rows)
        a,b=x[A],x[B]
        bound=0.
        if max(np.ptp(a[:,0]),np.ptp(b[:,0]))<seam:
            bound=separation(a,b)
        if records is not None:records.append(dict(edge=A,face=B,depth=d,lower=bound))
        if not bound:peak=max(peak,d)
    return peak
