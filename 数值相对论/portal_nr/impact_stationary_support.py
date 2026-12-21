"""Quadratic particle support transported through the fixed portal atlas.

The moving-atlas halo constructor tests whether two time-dependent
coordinate systems can still be continued. That test is irrelevant
here. We remap a *spatial* point on the handoff slice, with all spatial
basis factors, and freeze the operator. Existing Graph.distribute then
uses exactly its volume-weighted transpose, including corner transfers.
"""
import numpy as np
if __package__:
    from . import impact_bridge_exterior_exchange as exchange
    from . import impact_bridge_exterior_inset as inset
    from . import impact_bridge_exterior_map as mp
else:
    import impact_bridge_exterior_exchange as exchange
    import impact_bridge_exterior_inset as inset
    import impact_bridge_exterior_map as mp


def exterior_pad(g,*,dx=None,outer=None):
    """Exterior margin containing every potential collar interpolation node.

    The absolute meridian radius and axial extent beyond a mouth are
    bounded by the last mesh coordinate. A crossing lands inside a disk
    and cannot enlarge this bound. Reserve strict slack for the right
    vertex of a linear stencil at any exact integer-grid coincidence.
    """
    a=g.rim.pair.a
    h=.33*a if dx is None else float(dx)
    edge=1.8*a if outer is None else float(outer)
    limit=max(a,.5*(g.size-1)*g.dx)
    return max(1.2*a,limit+.01*h-edge)


def continue_disk(r,s,side,P,J,H=None):
    """Continue an incident point beyond a second or later inward cut.

    P already describes the opposite mouth. An additional crossing
    translates its transverse coordinate by side*b and its axial
    coordinate by 2*side*W(s,Y). Both the tilt derivative and the
    Hessian enter the material frame. The projected mouths are bounded
    circles, so the strictly monotone X shift gives a finite image count.
    The arguments are fresh output arrays from the first continuation.
    """
    p=r.pair
    if not len(P):return P,J,H
    W=mp.W(r,s,P[:,1])
    if not np.any(-side*P[:,2]>=2.*W):return P,J,H
    k=p.gamma**2*p.v
    if r.slicing is not None:
        _,dy,ddy=r.slicing.profile(P[:,1])
    for _ in range(int(np.ceil(2.*p.R/p.b))):
        j=(-side*P[:,2]>=2.*W)&(np.hypot(P[:,0]+side*p.b,P[:,1])<p.R)
        if not j.any():break
        P[j,0]+=side[j]*p.b
        P[j,2]+=2.*side[j]*np.broadcast_to(W,side.shape)[j]
        alpha=-2.*k*side[j]
        J[j,3,0]+=alpha
        if r.slicing is not None:
            J[j,3]+=(alpha*dy[j])[:,None]*J[j,2]
            if H is not None:
                H[j,3]+=alpha[:,None,None]*(
                    ddy[j,None,None]*J[j,2,:,None]*J[j,2,None,:]+dy[j,None,None]*H[j,2])
    return P,J,H


def _outer(g,s,X,rho,xi):
    """Spatial collar-to-exterior derivative, without a moving lab clock."""
    r=g.rim
    p=r.pair
    phi=X[:,2]/p.R
    side=np.sign(X[:,0])
    c,t=np.cos(phi),np.sin(phi)
    y=rho[:,0]*t
    P=np.column_stack((rho[:,0]*c+side*.5*p.b,y,xi[:,0]+side*mp.W(r,s,y)))
    J=np.broadcast_to(np.eye(4),(len(P),4,4)).copy()
    J[:,1,1:3]=rho[:,1:3]*c[:,None]
    J[:,2,1:3]=rho[:,1:3]*t[:,None]
    J[:,1,3]=-y*g.basis[3,3]/p.R
    J[:,2,3]=rho[:,0]*c*g.basis[3,3]/p.R
    J[:,3,1:3]=xi[:,1:3]
    J[:,3,3]=0.
    if r.slicing is not None:
        d=-side*p.gamma**2*p.v*r.slicing.profile(y)[1]
        J[:,3]+=d[:,None]*J[:,2]
    return P,J


def extension(graph,mask):
    """Return fixed-time Transfer/Corner rows in the order of mask."""
    return receivers(graph,graph.sites[0].xyz[mask])


def receivers(graph,x):
    """Pull back live fields at arbitrary nodes of the material lattice."""
    if __package__:from .impact_stationary_grid import static_ops
    else:from impact_stationary_grid import static_ops
    if not getattr(graph,'product',False):raise ValueError('need fixed spatial atlas')
    g,d=graph.sites[:2]
    s,r=graph.s,g.rim
    if not len(x):return []
    raw=x@g.basis[1:,1:]
    _,rho,xi,available=r.meridian(raw)
    if not available.all():raise ValueError('curved core must stay in the active collar')
    P,C=_outer(g,s,raw,rho,xi)
    side=np.sign(raw[:,0])
    u=side*xi[:,0]
    W=mp.W(r,s,P[:,1])
    radius=np.hypot(P[:,0]+side*.5*r.pair.b,P[:,1])
    lift=(u<=-r.atlas.shoulder)&(radius<r.pair.R)
    if mp.overlap(r):lift|=(u+2.*W<r.atlas.shoulder)&(radius<r.pair.R)
    ops=[]
    if lift.any():
        ids=np.flatnonzero(lift)
        Q,B=inset.jets(g,s,x[lift])[:2]
        Q,B,_=continue_disk(r,s,side[lift],Q,B)
        valid,idx,w,grad=exchange._nodes((Q-d.origin)/d.dx,graph.active[1],False)
        if mp.overlap(r):
            valid&=abs(Q[:,2])+r.atlas.shoulder<=2.*mp.W(r,s,Q[:,1])
        if valid.any():
            ops.append(exchange.Transfer(1,ids[valid],idx[valid],w[valid],grad[valid],
                                         B[valid],None,d.dx))
        miss=~valid
        if miss.any():
            R,L,_=mp.disk(d,s,Q[miss])
            P[ids[miss]]=R
            C[ids[miss]]=L@B[miss]
            lift[ids[miss]]=False
    remaining=np.flatnonzero(~lift)
    if len(remaining):
        e=graph.sites[3]
        if np.any(abs(P[remaining])>abs(e.origin)):
            raise ValueError('material support leaves the finite exterior domain')
    # Bound the candidate lists of the corner search even after an
    # initially empty region first acquires a large number of labels.
    for i in range(0,len(remaining),256):
        ids=remaining[i:i+256]
        batch=graph.plan(P[ids],C[ids],0)
        for edge in batch:edge.dst=ids[edge.dst]
        ops.extend(batch)
    return static_ops(ops)
