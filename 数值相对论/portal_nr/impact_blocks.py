"""Conforming blocks of a collision chart, with one physical owner per point.

The field uses a single, shared array of tensor components in the chart's
orthonormal incident coordinates. A stencil borrow is a view of the SAME
RK stage, including the two central banks and nonzero matter on either bank.
The axial partition is at xi=0 in the throat. This is not an identification
of opposite lab points. Different charts communicate using impact_atlas.
"""
from dataclasses import dataclass
from itertools import product
import math
import numpy as np


@dataclass(frozen=True)
class Block:
    owned:tuple
    donor:tuple
    local:tuple


def blocks(shape,cut=None,max_points=None):
    """Split the interior, always retaining one layer of borrowed neighbors."""
    nx,ny,nz=map(int,shape)
    if min(shape)<3:raise ValueError('grid has no stencil interior')
    edges=[[1,n-1] for n in (nx,ny,nz)]
    if cut is not None:
        if not 1<cut<nz-1:raise ValueError('disk cut needs active cells on both banks')
        edges[2].insert(1,int(cut))
    if max_points is not None:
        if not math.isfinite(max_points) or max_points<27:
            raise ValueError('a GH tile needs one cell and its 26 neighbors')
        while True:
            widths=[max(np.diff(row)) for row in edges]
            if math.prod(int(w)+2 for w in widths)<=max_points:break
            i=int(np.argmax(widths))
            row=edges[i]
            j=int(np.argmax(np.diff(row)))
            row.insert(j+1,(row[j]+row[j+1])//2)
    for ranges in product(*(list(zip(row,row[1:])) for row in edges)):
        owned=tuple(slice(a,b) for a,b in ranges)
        donor=tuple(slice(a-1,b+1) for a,b in ranges)
        yield Block(owned,donor,(slice(1,-1),)*3)


def layout(c,*,cap=256*1024):
    shape=c.xyz.shape[:3]
    cut=None
    if c.mesh.tangent:
        z=c.xyz[0,0,:,2]
        cut=int(np.searchsorted(z,0.))
    return tuple(blocks(shape,cut,cap))


def rhs(c,g,gt,T,A,B,*,max_points=256*1024):
    if __package__:from . import impact_gravity
    else:import impact_gravity
    spatial=getattr(c,'reference_derivatives',None)
    if spatial is not None and max_points==256*1024:
        max_points=max(27,min(max_points,math.prod(g.shape[:3]))*(13*16+4)//(19*16+4))
    tiles=layout(c,cap=max_points)
    extra=dict(damping=.5/c.pair.h,compact=True,spatial=spatial)
    if len(tiles)==1:
        return impact_gravity.rhs(g,gt,T,c.mesh.dx,A,B,**extra)
    acc=np.zeros_like(g)
    peaks={}
    for tile in tiles:
        box=tile.donor
        def reference(a):
            return tuple(x[box] if np.ndim(x) else x for x in a)
        if spatial is not None:extra['spatial']=tuple(m[box] for m in spatial)
        da,d=impact_gravity.rhs(g[box],gt[box],T[box],c.mesh.dx,reference(A),reference(B),**extra)
        acc[tile.owned]=da[tile.local]
        for k,v in d.items():peaks[k]=max(v,peaks.get(k,0.))
    return acc,peaks


def flux(c,g,gt,density,M,A,B,*,max_points=256*1024):
    """Evolve the temporal row with the same block partition as the wave.

    A local one-cell borrow suffices for the first divergence. The wider
    compatibility operator is evaluated in shared storage after assembly.
    """
    if __package__:from . import impact_flux
    else:import impact_flux
    spatial=getattr(c,'reference_derivatives',None)
    if spatial is not None and max_points==256*1024:
        # The extra reference derivative arrays are live only during
        # the conservation kernel. Tile to the budgeted GH working set.
        max_points=max(27,min(max_points,math.prod(g.shape[:3]))*(13*16+4)//(18*16+4))
    tiles=layout(c,cap=max_points)
    if len(tiles)==1:return impact_flux.rhs(g,gt,density,M,c.mesh.dx,A,B,spatial)
    delta=np.empty_like(density)
    rate=np.zeros_like(M)
    for tile in tiles:
        box=tile.donor
        def reference(a):
            return tuple(x[box] if np.ndim(x) else x for x in a)
        _,d,r=impact_flux.rhs(g[box],gt[box],density[box],M[box],c.mesh.dx,reference(A),reference(B),
                              None if spatial is None else tuple(m[box] for m in spatial))
        # Boundary stress is also needed by the direct source audit. Own
        # the outer ghost only if there is no physical neighbor beyond it.
        owns=tuple(slice(0 if k.start==1 else k.start,n if k.stop==n-1 else k.stop)
                   for k,n in zip(tile.owned,g.shape))
        local=tuple(slice(k.start-z.start,k.stop-z.start) for k,z in zip(owns,box))
        delta[owns]=d[local]
        rate[tile.owned]=r[tile.local]
    return A[2]+B[2]+delta,delta,rate


def manifest(c):
    if __package__:from .impact_atlas import Atlas
    else:from impact_atlas import Atlas
    if c.mesh.tangent:
        q=c.pair
        a=Atlas.from_throat(q)
        # Exact equality of central time and s is confined to the plateau.
        s=c.t
        # A purely local run can still use tau outside this overlap.
        if np.max(abs(c.xyz[0,0,:,2]))>a.core:
            return dict(clock='throat',tau=q.contact+c.t,constant_s=False)
    else:
        p=c.pair
        if p.b!=p.R:return dict(clock='lab',T=p.contact+c.t)
        a=Atlas(p)
        s=float(a.from_external(c.t))
    tiles=layout(c)
    return dict(s=s,lab_time=float(a.clock(s)),central_time=float(a.throat.contact+s),
                chart='central' if c.mesh.tangent else 'outer_Y_positive',
                reflection_Y=not bool(c.mesh.tangent),
                gh_blocks=[[ [int(k.start),int(k.stop)] for k in tile.owned] for tile in tiles],
                physical_interior=math.prod(int(n)-2 for n in c.xyz.shape[:3]),
                material_labels=math.prod(c.mesh.shape))
