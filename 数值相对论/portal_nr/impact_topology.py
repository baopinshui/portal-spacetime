"""Checks in the reference atlas, independent of embedded Euclidean distance.

The two disk cuts and the periodic collar are part of the definition of
the manifold. Motion of a phase or of the metric does not create an edge.
Only edges with actual live finite-difference/interpolation support count.
"""
import numpy as np
from numba import njit
from scipy import ndimage


def check_rows(graph,mask,edges):
    """The exchange kernel writes every output row exactly once."""
    count=int(mask.sum())
    visits=np.zeros(count,dtype=np.int32)
    worst=0.
    for op in edges:
        if not len(op.dst):continue
        if np.any((op.dst<0)|(op.dst>=count)):
            raise ValueError('invalid chart receiver')
        visits+=np.bincount(op.dst,minlength=count).astype(np.int32)
        if not np.isfinite(op.w).all() or np.min(op.w)<-2.e-13:
            raise ValueError('invalid overlap weight')
        worst=max(worst,float(abs(op.w.sum(axis=1)-1.).max()))
        for tile,ids in _readers(op):
            live=graph.active[tile].ravel()
            if ids.size and (ids.min()<0 or ids.max()>=len(live) or not live[ids].all()):
                raise ValueError('overlap reads an inactive donor')
    if not (visits==1).all():raise ValueError('missing or duplicated chart receiver')
    if worst>1.e-10:raise ValueError('overlap does not preserve constant data')
    return worst


def _readers(op):
    if hasattr(op,'src'):yield op.src,op.idx
    else:
        for tile,_,idx,_ in op.readers:yield tile,idx


def seams(graph):
    """Fast, stage-local check before any exchange into uninitialized arrays."""
    g,d,o,e=graph.sites
    ring,inner,outer,far=graph.active
    if g.rim.slicing is not None:
        if (~e.ring_valid&~g.halo&~ring).any():raise ValueError('missing curved core')
        mid=g.size//2
        if not ring[mid-1:mid+1,g.guard:-g.guard,:].all():
            raise ValueError('broken periodic throat')
        for tile,active in ((d,inner),(o,outer)):
            if not active[:,:,tile.layers][tile.inside].all():
                raise ValueError('hole on a glued disk')
        if not far[e.far].all():raise ValueError('outer boundary intersects cut')
    return max(check_rows(graph,mask,ops) for mask,ops in zip(
        (*graph.targets,graph.deep),(*graph.edges,graph.inset)))


def handle(graph):
    """Witness one passage through the throat and return through the outer box.

    Cut the outward disk at xi=0. Starting just off either side of the
    *same* central trace, walk only face neighbours on the corresponding
    bank. Each path must reach a positive, ordinary (unlifted) interpolation
    edge into the same face-connected far exterior. This excludes the
    spurious shortcut of returning through the other disk or its ghosts.
    """
    d,e=graph.sites[2:]
    owned,free=graph.active[2:]
    mid=d.layers
    i,j=np.array(owned.shape[:2])//2
    if not owned[i,j,mid] or not d.outward:
        raise ValueError('missing outward disk crossing')
    ids,_=ndimage.label(free)
    ocean=int(ids[0,0,0])
    if not ocean or not (ids[e.far]==ocean).all():
        raise ValueError('no common exterior return path')
    target=graph.targets[2]
    direct=np.zeros(int(target.sum()),bool)
    for op in graph.edges[2]:
        if getattr(op,'src',None)!=3:continue
        direct[op.dst]=((op.w>0.)&(ids.ravel()[op.idx]==ocean)).any(axis=1)
    hits=[]
    for sign in (-1,1):
        side=sign*d.xyz[...,2]>0.
        parts,_=ndimage.label(owned&side)
        start=int(parts[i,j,mid+sign])
        if not start:raise ValueError('unsupported side of the disk crossing')
        near=ndimage.binary_dilation(parts==start)&side
        hits.append(int((near[target]&direct).sum()))
    if min(hits)==0:raise ValueError('missing independent exterior return from a disk bank')
    return dict(exterior_returns=hits,throat_crossings=1)


def connected(graph):
    """Contract each chart component, then connect via actual positive weights.

    The vacuum box alone may have several components after excision.
    Test its union with the curved core and both disk charts. A component
    touching only an excised or zero-weight node is not connected.
    """
    if __package__:from .impact_bridge_exterior_exchange import fringe
    else:from impact_bridge_exterior_exchange import fringe
    ids=[]
    parts=[]
    total=0
    for i,live in enumerate(graph.active):
        a,n=ndimage.label(live,structure=ndimage.generate_binary_structure(3,2))
        if not n:raise ValueError('empty parent chart')
        ids.append(a)
        parts.append(range(total,total+n))
        total+=n
    links=[set() for _ in range(total)]
    def join(a,b):
        links[a].add(b)
        links[b].add(a)
    # Periodicity in phi, including the mixed derivative stencil.
    a=ids[0]
    for k in range(1,len(parts[0])+1):
        for j in np.unique(a[fringe(a==k,True)]):
            if j:join(k-1,int(j)-1)
    for tile,ops in enumerate(graph.edges):
        target=graph.targets[tile]
        if not np.array_equal(target,fringe(graph.active[tile],tile==0)):
            raise ValueError('incomplete finite difference halo')
        for k,receiver in enumerate(parts[tile],start=1):
            used=fringe(ids[tile]==k,tile==0)[target]
            for op in ops:
                if not len(op.dst):continue
                use=(op.w>0.)&used[op.dst,None]
                if not use.any():continue
                if hasattr(op,'src'):
                    source=ids[op.src].ravel()[op.idx[use]]+parts[op.src].start-1
                else:
                    keys=np.full(op.size,-1,dtype=np.int32)
                    for h,j,index,_ in op.readers:
                        keys[j]=ids[h].ravel()[index]+parts[h].start-1
                    source=keys[op.lookup[use]]
                    if (source<0).any():raise ValueError('missing corner donor')
                for j in np.unique(source):join(receiver,int(j))
    reached={0}
    todo=[0]
    while todo:
        for j in links[todo.pop()]:
            if j not in reached:
                reached.add(j)
                todo.append(j)
    if len(reached)!=total:raise ValueError('disconnected atlas component')
    return dict(handle(graph),components_per_chart=list(map(len,parts)),connected_components=1,
                overlap_weight_error=seams(graph),azimuthal_sites=graph.sites[0].nz,
                disk_sites=[int(d.inside.sum()) for d in graph.sites[1:3]])


@njit
def _metric(reference,remainder,active):
    """Three Cholesky pivots and minus g^ss. No inverse or regularization."""
    lower=np.inf
    volume=np.inf
    for i in range(active.shape[0]):
        for j in range(active.shape[1]):
            for k in range(active.shape[2]):
                if not active[i,j,k]:continue
                g=reference[i,j,k]+remainder[i,j,k]
                x=g[1,1]
                if not x>0.:raise ArithmeticError('nonpositive spatial metric')
                y=g[2,2]-g[1,2]**2/x
                if not y>0.:raise ArithmeticError('nonpositive spatial metric')
                a=g[2,3]-g[1,2]*g[1,3]/x
                z=g[3,3]-g[1,3]**2/x-a*a/y
                if not z>0.:raise ArithmeticError('nonpositive spatial metric')
                u=g[0,2]-g[1,2]*g[0,1]/x
                v=g[0,3]-g[1,3]*g[0,1]/x-a*u/y
                lapse2=-g[0,0]+g[0,1]**2/x+u*u/y+v*v/z
                if not (np.isfinite(lapse2) and lapse2>0.):
                    raise ArithmeticError('no regular common time on the live metric')
                lower=min(lower,1./lapse2)
                volume=min(volume,x*y*z)
    return lower,volume


def current(bundle):
    """Monitor the metric actually evolved, separately from reference geometry."""
    g=bundle.grid
    graph=bundle.exterior.graph(g.s)
    values=[_metric(tile.G,tile.state[0],mask) for tile,mask in zip(graph.sites,graph.active)]
    pos=g.ring.positions(g.state[2])[...,:2]
    h=g.dx
    q=(pos-g.origin[:2])/h
    margin=float(np.minimum(q-.5,(g.size-1.5)-q).min())
    if margin<=0.:raise ValueError('moving ring leaves the collar gather stencil')
    return dict(connected(graph),min_minus_gss=min(v[0] for v in values),
                min_spatial_determinant=min(v[1] for v in values),
                collar_margin_cells=margin,overlap_weight_error=graph.weight_error)
