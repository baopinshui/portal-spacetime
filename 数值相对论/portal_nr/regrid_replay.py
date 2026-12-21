"""v8 collar replay on nested meshes. No state or stored frame is modified.

Every stencil samples the same current frame, including a coarse restriction
using only inherited nodes. At a join the new information is admitted with a
quintic partition of unity in physical time. Contributions from consecutive
refinements telescope, so a second join does not reset an unfinished first
one. Jets are supplied at temporal knots for the usual cubic Hermite reader.
"""
from dataclasses import dataclass
from itertools import product

import numpy as np


def _tiles(nodes,width):
    start=nodes//width*width
    for base in np.unique(start):
        idx=np.flatnonzero(start==base)
        yield int(base),idx,nodes[idx]-base


@dataclass
class Restriction:
    axes: tuple
    take: tuple
    native: bool
    start: float
    end: float

    def values(self,grid,step,idx,anchor):
        """Gather 4^3 old-grid donors, possibly noncontiguous on disk."""
        x,y=(keep[q-1:q+3] for q,keep in zip(idx,self.take))
        z=np.arange(idx[2]-1,idx[2]+3)%grid.shape[3]
        grid._select(anchor)
        if grid.raw:
            return grid._get(step)[(slice(None),*np.ix_(x,y,z))]
        a=np.empty((20,4,4,4))
        for tile in product(*map(_tiles,(x,y,z),grid._window.side)):
            key,dst,src=zip(*tile)
            block=grid._get(key)[step-grid._base]
            a[(slice(None),*np.ix_(*dst))]=block[(slice(None),*np.ix_(*src))]
        return a


def _restriction(grid,axes,native,start,end):
    coarse=[]
    indices=[]
    for a,b in zip(axes,grid.axes):
        # Newly covered outer guard nodes have no prior observations. Keep
        # these nodes, preserving all original interior cubic stencils.
        old=np.r_[b[b<a[0]],a,b[b>a[-1]]]
        keep=b.searchsorted(old)
        if keep[-1]>=len(b) or not np.array_equal(b[keep],old):
            raise ValueError('continuous replay requires nested collar grids')
        coarse.append(old)
        indices.append(keep)
    return Restriction(tuple(coarse),tuple(indices),native,start,end)


def _duration(reader,steps,i,sign=1):
    # A stopped prefix must not compress the entire transition into its
    # last published interval. Extrapolate only the transition duration,
    # never any field or query time.
    n=min(steps,reader.last-i if sign>0 else i-reader.first)
    j=i+sign*n
    span=sign*(reader.time_at(j)-reader.time_at(i))
    if n<steps:
        dt=(sign*(reader.time_at(j)-reader.time_at(j-sign)) if n else reader._grid(i).ds[0])
        span+=(steps-n)*dt
    return span


def weight(tau,start,end):
    """Value and physical time derivative of a quintic transition."""
    if tau<=start:return 0.,0.
    if tau>=end:return 1.,0.
    dt=end-start
    u=(tau-start)/dt
    return u**3*(10.-15.*u+6.*u*u),30.*u*u*(1.-u)**2/dt


def configure(reader,steps):
    """Precompute small axis maps only. Zero selects legacy point reconstruction."""
    if not isinstance(steps,(int,np.integer)) or steps<0:
        raise ValueError('regrid_steps must be a nonnegative integer')
    active=[]
    prev=None
    plans=[]
    for g in reader._grids.values():
        marker=g.info.get('continuous')
        if not steps or not isinstance(marker,dict):
            active=[]
        else:
            i=g.first
            start=reader.time_at(i)
            active=[p for p in active if p[-1]>start]
            native=bool(g.info.get('adm_transfer'))
            if prev is not None:
                old_axes=prev.axes
                old_native=bool(prev.info.get('adm_transfer'))
            else:
                old_axes=g.axes
                old_native=False if marker.get('component_join_step')==i else native
            if native!=old_native or any(not np.array_equal(a,b) for a,b in zip(old_axes,g.axes)):
                n=min(i+steps,reader.last)
                end=reader.time_at(n) if n==i+steps else start+_duration(reader,steps,i)
                active.append((old_axes,old_native,start,end))
        plans.append((g,tuple(_restriction(g,*p) for p in active)))
        prev=g
    for g,plan in plans:
        g._restrictions=plan


def reconstruct(grid,step,tau,xyz,anchor,native):
    """Blend same-knot spatial estimates in the current native coordinates.

    P0 + sum w_i (P_i-P_{i-1}) is evaluated in reverse. The term with
    w'_i belongs to the time derivative AND its three spatial derivatives.
    """
    jet=grid._spatial_jets(step,xyz,anchor,adm_output=native)
    fine=jet
    for p in reversed(grid._restrictions):
        if tau>=p.end:
            continue
        coarse=grid._spatial_jets(step,xyz,anchor,adm_output=native,restriction=p)
        if tau==p.start:
            jet=coarse
        else:
            w,rate=weight(tau,p.start,p.end)
            delta=coarse-fine
            jet=jet+(1.-w)*delta
            jet[1]-=rate*delta[0]
        fine=coarse
    return jet


def exterior_windows(reader):
    """Birth and retirement of fine Cartesian blocks, indexed by coarse key.

    Only fine-minus-coarse residuals receive a window. Base samples are
    always retained. A key can disappear and later be reintroduced.
    """
    spans={g:{} for g in reader._grids.values()}
    steps=reader.regrid_steps
    if not steps:return spans
    grids=list(spans)
    prev=set()
    for idx,g in enumerate(grids):
        fine=set(map(tuple,g.info.get('atlas',{}).get('fine',())))
        if idx and isinstance(g.info.get('continuous'),dict):
            first=g.first
            t=reader.time_at(first)
            for sign,keys in ((1,fine-prev),(-1,prev-fine)):
                if not keys:continue
                boundary=t+sign*_duration(reader,steps,first,sign)
                j=idx if sign==1 else idx-1
                while 0<=j<len(grids):
                    h=grids[j]
                    if not isinstance(h.info.get('continuous'),dict):break
                    if sign>0 and reader.time_at(h.first)>=boundary:break
                    if sign<0 and reader.time_at(grids[j+1].first)<=boundary:break
                    keys.intersection_update(map(tuple,h.info.get('atlas',{}).get('fine',())))
                    if not keys:break
                    for key in keys:
                        spans[h].setdefault(key,[]).append((t,boundary,sign))
                    j+=sign
        prev=fine
    return spans


def block_weights(windows,tau):
    weights={}
    for key,spans in windows.items():
        a,b=1.,0.
        for t,boundary,sign in spans:
            w,dw=weight(sign*tau,sign*t,sign*boundary)
            a,b=a*w,b*w+sign*a*dw
        if a!=1.:weights[key]=(a,b)
    return weights
