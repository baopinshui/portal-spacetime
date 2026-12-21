"""Linear precision mortar at a multi-chart corner.

Where an 8-point tensor stencil would cross an excision, use the union of
actual active points in the common vacuum chart. The time derivative of
the shape functions is included. Crossing a disk requires the actual
connected bank, using its lifted coordinates and tensor basis.
"""
import numpy as np
from scipy.spatial import cKDTree
if __package__:
    from . import impact_bridge_exterior_map as mp
else:
    import impact_bridge_exterior_map as mp


def available(graph):
    e=graph.e
    g=e.grid
    s=graph.s
    p=g.rim.pair
    W=mp.W(g.rim,s,e.xyz[:1,:,:1,1])
    coords=[]
    kinds=[]
    indices=[]
    traces=[]
    # Discard the remote box before building the near-interface search.
    for k,(tile,active) in enumerate(zip(graph.sites,graph.active)):
        keep=active
        if k==0:keep=keep&e.ring_valid
        elif k==3:
            keep=keep&(abs(tile.xyz[...,2])<=W+e.outer+4.*e.dx)
        idx=np.flatnonzero(keep)
        x=tile.xyz.reshape(-1,3)[idx]
        if k==0:P=mp.collar(g,s,x@g.basis[1:,1:],geometry=False)
        elif k==3:P=x
        else:P=mp.disk(tile,s,x)[0]
        coords.append(P)
        kinds.append(np.full(len(P),k))
        indices.append(idx)
        traces.append(np.zeros(len(P),bool))
        if k in (1,2):
            # One dynamical node at xi=0 has two one-sided images in
            # the exterior. Each uses its own position, boost and speed,
            # but the transpose deposits to the same disk unknown.
            cut=x[:,2]==0.
            Q=mp.disk(tile,s,x[cut],opposite_trace=True)[0]
            coords.append(Q)
            kinds.append(np.full(len(Q),k))
            indices.append(idx[cut])
            traces.append(np.ones(len(Q),bool))
    P=np.concatenate(coords)
    return cKDTree(P),np.concatenate(kinds),np.concatenate(indices),np.concatenate(traces)


def frame(graph,index,k,opposite_trace):
    tile=graph.sites[k]
    x=tile.xyz.reshape(-1,3)[index]
    if k==0:
        B=mp.collar(tile,graph.s,x@tile.basis[1:,1:])[1]
    elif k==3:
        B=np.broadcast_to(np.eye(4),(len(x),4,4))
    else:
        B=mp.disk(tile,graph.s,x,opposite_trace=opposite_trace)[1]
    return np.linalg.inv(B),B[:,1:,0]


def coefficients(A,dA,ok,d2,dd,*,partial=False):
    # q=A c, w=diag(alpha) q, A^T w=(1,0,0,0).
    # Use a compact C1 distance weight and eliminate any negative arms.
    alpha=np.where(ok,(1.-d2)**2/(.03+d2),0.)
    dalpha=np.where(ok,-dd*(1.-d2)*(1.06+d2)/(.03+d2)**2,0.)
    eye=np.eye(4)
    left=np.arange(len(A))
    c=np.zeros((len(A),4))
    inv=np.zeros((len(A),4,4))
    for _ in range(A.shape[1]):
        M=A[left].swapaxes(-1,-2)@(alpha[left,:,None]*A[left])
        regular=np.linalg.det(M)>1.e-21
        live=left[regular]
        if not len(live):break
        inv[live]=np.linalg.inv(M[regular])
        c[live]=inv[live,:,0]
        q=(A[live]@c[live,:,None])[...,0]
        arm=(alpha[live]>0.)&(q<0.)
        left=live[arm.any(1)]
        if not len(left):break
        alpha[live]=np.where(arm,0.,alpha[live])
        dalpha[live]=np.where(arm,0.,dalpha[live])
    q=(A@c[...,None])[...,0]
    w=alpha*q
    m=(A.swapaxes(-1,-2)@w[...,None])[...,0]-eye[0]
    supported=(np.max(abs(m),axis=-1)<1.e-10)&(w.min(1)>=0.)
    if not partial and not supported.all():
        raise ValueError(f'no positive corner stencil for {int((abs(m).max(1)>=1.e-10).sum())} points')
    t=A.swapaxes(-1,-2)@(alpha[:,:,None]*dA)
    dm=t+t.swapaxes(-1,-2)+A.swapaxes(-1,-2)@(dalpha[:,:,None]*A)
    dc=-inv@dm@c[...,None]
    dw=dalpha*q+alpha*(dA@c[...,None]+A@dc)[...,0]
    return (w,dw,supported) if partial else (w,dw)


def through_throat(graph):
    """Extend the donor search through one open disk on the inward sheet.

    Donors stay between the two cuts, including the opposite inward
    trace. In normalized zeta, each extra image is at 1<|zeta|<=3.
    Neither outward faces nor duplicate xi=0 images are included.
    """
    tree,kinds,index,trace=graph.search
    r=graph.e.grid.rim
    P=tree.data
    gap=mp.W(r,graph.s,P[:,1])
    xyz=[P]
    active=[np.arange(len(P))]
    hosts=[np.zeros(len(P),np.int8)]
    for sign in (-1,1):
        rho=np.hypot(P[:,0]-sign*r.pair.b*.5,P[:,1])
        depth=gap-sign*P[:,2]
        good=(kinds<=1)&(rho<r.pair.R)&(depth>0.)
        good&=(depth<2.*gap)|((depth==2.*gap)&(kinds==1))
        ids=np.flatnonzero(good)
        xyz.append(mp.unfold(r,graph.s,P[ids],sign)[0])
        active.append(ids)
        hosts.append(np.full(len(ids),sign,np.int8))
    sel=np.concatenate(active)
    return cKDTree(np.concatenate(xyz)),kinds[sel],index[sel],trace[sel],np.concatenate(hosts)


def _sheet_coordinates(P,C,Y,motion,width,W,gap,k,*,slicing=None):
    """Affine trial functions in X,Y,zeta, zeta=w/W(s,Y).

    The common multiplier W(P) conditions the axial column. Keep the
    compact distance kernel in physical grid units. For a moving point
    on a tilted slice, dW/ds=-k*(1+offset'(Y)*dY/ds). Apply the chain
    rule independently to receiver width W and donor width gap.
    """
    A=np.ones(Y.shape[:-1]+(4,))
    A[:,:,1:]=(Y-P[:,None])/width
    dA=np.zeros_like(A)
    dA[:,:,1:]=(motion-C[:,None,1:,0])/width
    d2=(A[:,:,1:]**2).sum(axis=-1)
    dd=2.*(A*dA).sum(axis=-1)
    ratio=W[:,None]/gap
    z=Y[:,:,2]/gap
    A[:,:,3]=(W[:,None]*z-P[:,None,2])/width
    dilation=1.-ratio
    if slicing is not None:
        if C[:,2,0].any():
            dilation+=(slicing.profile(P[:,1])[1]*C[:,2,0])[:,None]
        if motion[:,:,1].any():
            dilation-=ratio*slicing.profile(Y[:,:,1])[1]*motion[:,:,1]
    dA[:,:,3]=(ratio*motion[:,:,2]-C[:,None,3,0]-k*dilation*z)/width
    return A,dA,d2,dd


class Corner:
    def __init__(self,graph,P,C,dst,*,dC=None,partial=False,connected=False,inward=False):
        self.dst=dst
        self.missing=dst[:0]
        e=graph.e
        g=e.grid
        p=g.rim.pair
        W=np.broadcast_to(mp.W(g.rim,graph.s,P[:,1]),(len(P),))
        if graph.search is None:graph.search=available(graph)
        tree,kinds,index,trace=graph.search
        if connected:
            if graph.lift_search is None:graph.lift_search=through_throat(graph)
            tree,kinds,index,trace,host=graph.lift_search
        self.J=C
        self.dJ=dC
        self.readers=[]
        tol=(4. if connected else 3.)*max(g.dx,e.dx)
        # Use straight segments in (X,Y,zeta), not in (X,Y,w).
        # The physical cut is then exactly zeta=+/-1 throughout a
        # segment, even on the shoulder of the transverse ramp. A
        # segment either misses the whole closed disk in projection
        # or stays on its own open side, up to a known donor trace.
        # Keep all eligible arms. Dropping the last ones by distance
        # can remove the only supporting axial plane in a narrow gap.
        distance,idx=tree.query(P,k=min(512 if connected else 256,tree.n))
        ok=distance<tol
        Y=tree.data[idx]
        gap=mp.W(g.rim,graph.s,Y[:,:,1])
        offset=Y[:,:,:2]-P[:,None,:2]
        square=(offset*offset).sum(axis=-1)
        for sign in (-1,1):
            x=P[:,None,:2]-np.array([sign*p.b/2.,0.])
            prod=(offset*x).sum(axis=-1)
            center=np.divide(-prod,square,out=np.zeros_like(square),where=square>0.)
            t=np.where(center<0.,0.,np.where(center>1.,1.,center))
            radius2=((x+t[:,:,None]*offset)**2).sum(axis=-1)
            here=sign*P[:,None,2]
            there=sign*Y[:,:,2]
            ahead=(here>W[:,None])&((there>gap)|((there==gap)&(kinds[idx]==2)))
            behind=(here<W[:,None])&((there<gap)|((there==gap)&(kinds[idx]==1)))
            if connected:
                # The lifted donor projects strictly inside the disk.
                # If the receiver is strictly between the cuts, its
                # projection may be on the rim: convexity still puts
                # every subsequent point, including the crossing, in
                # the open disk. An actual cut endpoint must itself be
                # strictly interior. Never take a path through the rim.
                crossing=host[idx]==-sign
                radius=(x*x).sum(axis=-1)
                legal=(abs(P[:,None,2])<W[:,None])&(radius<=p.R**2)
                if inward:
                    legal|=(abs(P[:,None,2])==W[:,None])&(radius<p.R**2)
                    behind|=(here==W[:,None])&((there<gap)|((there==gap)&(kinds[idx]==1)))
                ok&=np.where(crossing,legal,(radius2>p.R**2)|ahead|behind)
            else:
                ok&=(radius2>p.R**2)|ahead|behind
        count=ok.sum(1).max()
        if count==0 and partial:
            self.missing=dst
            self.dst=dst[:0]
            return
        if count==0:raise ValueError('no admissible arm on this disk face')
        if count<idx.shape[1]:
            keep=np.argsort(~ok,axis=1,kind='stable')[:,:count]
            idx=np.take_along_axis(idx,keep,axis=1)
            ok=np.take_along_axis(ok,keep,axis=1)
            Y=tree.data[idx]
            gap=mp.W(g.rim,graph.s,Y[:,:,1])
        # Distinct active nodes only. Avoid thousands of redundant maps.
        used,sub=np.unique(idx[ok],return_inverse=True)
        motion=np.zeros((len(used)+1,3))
        for k in range(4):
            u=np.flatnonzero(kinds[used]==k)
            if not len(u):continue
            i=index[used[u]]
            B,v=frame(graph,i,k,trace[used[u]])
            if connected:
                side=host[used[u]]
                if side.any():
                    _,L=mp.unfold(g.rim,graph.s,tree.data[used[u]],side)
                    B=B@L
                    v=v.copy()
                    v[:,2]-=L[:,3,0]
            motion[u]=v
            self.readers.append((k,u,i,B))
        self.size=len(used)+1
        self.lookup=np.full(idx.shape,len(used),int)
        self.lookup[ok]=sub.ravel()
        A,dA,d2,dd=_sheet_coordinates(P,C,Y,motion[self.lookup],tol,W,gap,p.gamma**2*p.v,
                                      slicing=g.rim.slicing)
        if connected:
            self.host=np.zeros(self.size,np.int8)
            self.host[:-1]=host[used]
        if not partial:
            self.w,self.dw=coefficients(A,dA,ok,d2,dd)
        else:
            w,dw,valid=coefficients(A,dA,ok,d2,dd,partial=True)
            self.missing=dst[~valid]
            self.dst=dst[valid]
            self.w,self.dw,self.lookup=w[valid],dw[valid],self.lookup[valid]
            self.J=C[valid]
            if dC is not None:self.dJ=dC[valid]

    def read(self,pairs):
        x=np.zeros((self.size,4,4))
        v=np.zeros_like(x)
        for k,j,i,B in self.readers:
            x[j],v[j]=[mp.at.tensor(a.reshape(-1,4,4)[i],B) for a in pairs[k]]
        if __package__:from .impact_bridge_exterior_exchange import _values
        else:from impact_bridge_exterior_exchange import _values
        y,t=_values(x,v,self.lookup,self.w,self.dw)
        rate=mp.at.tensor(t,self.J)
        if self.dJ is not None:
            extra=self.dJ.swapaxes(-2,-1)@y@self.J
            rate+=extra+extra.swapaxes(-2,-1)
        return mp.at.tensor(y,self.J),rate
