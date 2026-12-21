"""Incoming characteristic exchange for synchronized fine collision patches.

Exchange only dynamical increments. The affine branches and their first
derivatives have already been included analytically by Collision.rhs.
A borrowed field is never added to the metric, its slope, or the matter.
"""
import math
import numpy as np
from numba import njit,prange
if __package__:
    from . import impact_atlas as at, impact_material as mat, impact_bridge_volume as volume
else:
    import impact_atlas as at, impact_material as mat, impact_bridge_volume as volume


def _peak(a):return float(np.max(np.abs(a),initial=0.))


@njit(parallel=True)
def _jets(U,V,i,j,k,x,y,z,X,Y,Z):
    """Fused tensor-product Hermite value and first jet. Axes may be periodic."""
    count=len(i)
    value=np.empty((count,4,4))
    derivative=np.empty((count,4,4,4))
    for m in prange(count):
        for a in range(4):
            for b in range(4):
                g,t,d,e,f=0.,0.,0.,0.,0.
                for p in range(6):
                    for q in range(6):
                        u,v,w=0.,0.,0.
                        for r in range(6):
                            s=U[i[m,p],j[m,q],k[m,r],a,b]
                            u+=z[m,r]*s
                            v+=z[m,r]*V[i[m,p],j[m,q],k[m,r],a,b]
                            w+=Z[m,r]*s
                        h=x[m,p]*y[m,q]
                        g+=h*u
                        t+=h*v
                        d+=X[m,p]*y[m,q]*u
                        e+=x[m,p]*Y[m,q]*u
                        f+=h*w
                value[m,a,b]=g
                derivative[m,0,a,b]=t
                derivative[m,1,a,b]=d
                derivative[m,2,a,b]=e
                derivative[m,3,a,b]=f
    return value,derivative


def _corners(q,shape,ring):
    """Eight vertices, ordered by the three side bits of each cell."""
    base=np.floor(q).astype(np.int64)
    if np.any(base<0) or np.any((base+1)[:,:2]>=shape[:2]) or (
            not ring and np.any(base[:,2]+1>=shape[2])):
        raise ValueError('fine boundary leaves donor coordinates')
    a,b,c=np.indices((2,2,2)).reshape(3,8)
    i,j,k=base.T[:,:,None]
    vertices=((i+a)*shape[1]+j+b)*shape[2]+(k+c)%shape[2]
    return vertices,q-base


def _slopes(active,ids,axis,ring):
    """Dimensionless derivative at each physical node, shared by all cells."""
    stride=math.prod(active.shape[axis+1:])
    count=active.shape[axis]
    offsets=np.arange(-2,3)
    j=(ids//stride%count)[:,None]
    t=j+offsets
    if ring and axis==2:
        loc=ids[:,None]+stride*(t%count-j)
        valid=active.ravel()[loc]
    else:
        valid=(t>=0)&(t<count)
        loc=ids[:,None]+stride*offsets
        valid[valid]=active.ravel()[loc[valid]]
    left,right=valid[:,1],valid[:,3]
    both=left&right
    full=both&valid[:,0]&valid[:,4]
    if not (left|right).all():raise ValueError('isolated donor has no axial derivative')
    weight=np.zeros((len(ids),5))
    weight[both]=[0.,-.5,0.,.5,0.]
    weight[full]=np.array([1.,-8.,0.,8.,-1.])/12.
    weight[~left]=[0.,0.,-1.,1.,0.]
    weight[~right]=[0.,-1.,1.,0.,0.]
    weight[(~left)&valid[:,4]]=[0.,0.,-1.5,2.,-.5]
    weight[(~right)&valid[:,0]]=[.5,-2.,1.5,0.,0.]
    # Nonparticipating entries do not issue a read at a dead node.
    loc=np.where(weight!=0.,loc,ids[:,None])
    return loc,weight


def _coefficients(U,V,active,ids,axis,ring):
    """Values and mixed derivatives, generated in one fixed axis order."""
    if axis==3:
        return np.stack([f.reshape(-1,4,4)[ids] for f in (U,V)],axis=1)
    loc,w=_slopes(active,ids,axis,ring)
    rows,back=np.unique(loc.ravel(),return_inverse=True)
    below=_coefficients(U,V,active,rows,axis+1,ring)
    cells=below[back.reshape(loc.shape)]
    return np.stack((cells[:,2],np.einsum('ij,ij...->i...',w,cells)),axis=1)


@njit(parallel=True)
def _combine(coefficients,corners,W,D):
    count=len(corners)
    g=np.zeros((count,4,4))
    dg=np.zeros((count,4,4,4))
    for i in prange(count):
        for a in range(4):
            for b in range(4):
                for c in range(4):
                    j=corners[i,4*(a//2)+2*(b//2)+c//2]
                    k=4*(a%2)+2*(b%2)+c%2
                    x,y,z=W[0,i,a],W[1,i,b],W[2,i,c]
                    w=x*y*z
                    dx,dy,dz=D[0,i,a]*y*z,x*D[1,i,b]*z,x*y*D[2,i,c]
                    for m in range(4):
                        for n in range(4):
                            v=coefficients[j,k,0,m,n]
                            g[i,m,n]+=w*v
                            dg[i,0,m,n]+=w*coefficients[j,k,1,m,n]
                            dg[i,1,m,n]+=dx*v
                            dg[i,2,m,n]+=dy*v
                            dg[i,3,m,n]+=dz*v
    return g,dg


def _owned(g,q,ring,graph):
    """C1 Hermite interpolation that never reads across an excision.

    Four-point centered slopes are used on full stencils. At a cut,
    choose the derivative at the node from the available axial rays,
    keeping the same node coefficients on adjacent cells.
    """
    k=0 if ring else 1
    if graph.sites[k] is not g:raise ValueError('wrong receiver graph')
    active=graph.active[k]
    if ring:q[:,2]%=active.shape[2]
    vertices,fraction=_corners(q,active.shape,ring)
    ids,inverse=np.unique(vertices.ravel(),return_inverse=True)
    U,V=g.state[:2]
    if not active.ravel()[ids].all():
        # Some receivers use the actual stage halo, borrowed by the
        # parent's own transition map. Never read a zero-padded cell.
        allowed=graph.targets[k]
        # A retimed GH neighbour is a different spacetime event, even
        # though its integer indices agree with those of a child donor.
        changed=graph.retimed if ring else graph.disk_halo
        if changed is not None:allowed=allowed&~changed
        active=active|allowed
        if not active.ravel()[ids].all():raise ValueError('no live boundary interpolation cell')
        fields=tuple(site.state[:2] for site in graph.sites)
        U,V=U.copy(),V.copy()
        targets=np.flatnonzero(graph.targets[k])
        for op in graph.edges[k]:
            a,b=op.read(fields)
            U.reshape(-1,4,4)[targets[op.dst]]=a
            V.reshape(-1,4,4)[targets[op.dst]]=b
    C=_coefficients(U,V,active,ids,0,ring)
    W,D=(np.stack(w,axis=-1) for w in at._basis(fraction.T))
    return _combine(C.reshape(len(ids),8,2,4,4),inverse.reshape(vertices.shape),W,D/g.dx)


def _read(g,xyz,ring,graph=None):
    """Use only evolved donors. In particular, no padded constant axis at rho=0."""
    q=(xyz-g.origin)/g.dx
    if graph is not None:return _owned(g,q,ring,graph)
    n,m,l=g.state[0].shape[:3]
    if ring:q[:,2]=q[:,2]%l+3.
    (i,x,X),(j,y,Y),(k,z,Z)=[at._axis(a,b) for a,b in zip(q.T,(n,m,l+6 if ring else l))]
    if ring:
        k=(k-3)%l
        if np.any((i<=0)|(i>=n-1)|(j<=0)|(j>=m-1)):
            raise ValueError('fine halo reached an unowned collar guard')
    elif np.any((k<=0)|(k>=l-1)) or not g.inside[i[:,:,None],j[:,None,:]].all():
        raise ValueError('fine halo reached an unowned disk guard')
    return _jets(*g.state[:2],i,j,k,x,y,z,X/g.dx,Y/g.dx,Z/g.dx)


def sample(grid,c,xyz,*,disk=None,exterior=None):
    """Return delta g and its complete jet in the child's affine coordinates.

    The fine grid is fixed in its own coordinates. The lab overlap moves
    through the collar grid. A simple copy of the parent's V would drop
    the transport derivative and the Hessian terms from the tensor bases.
    """
    x=np.asarray(xyz,dtype=float)
    if x.ndim!=2 or x.shape[1]!=3 or not np.isfinite(x).all():raise ValueError('expected n by 3 positions')
    s,r=grid.s,grid.rim
    graph=None
    if exterior is not None:
        volume._same(exterior.s,s)
        graph=exterior.graph(s)
    if c.mesh.tangent:
        if disk is None or disk.grid is not grid:raise ValueError('central feedback needs a matching disk')
        volume._same(disk.s,s)
        if (c.pair!=r.atlas.throat or _peak(x[:,2])>r.atlas.core or
                (r.slicing is not None and _peak(x[:,1])>r.slicing.inner)):
            raise ValueError('central feedback requires a simultaneous disk patch')
        u,d=_read(disk,x,False,graph)
        return u,d,dict(disk=len(x),exterior=0,collar=0)
    if c.pair!=r.pair:raise ValueError('exterior parameters disagree')
    if r.slicing is not None and np.any(abs(x[:,1])<r.slicing.outer):
        raise ValueError('exterior feedback crosses the transverse clock ramp')
    g=np.empty((len(x),4,4))
    dg=np.empty((len(x),4,4,4))
    outside=np.zeros(len(x),dtype=bool)
    if exterior is not None:
        outside[:]=exterior.contains(s,x)
        if outside.any():
            g[outside],dg[outside]=exterior.sample(s,x[outside],full=False,jet=True)
    # One owner on the common plane. The other bank is a distinct event.
    bank=np.where(x[:,2]>=0.,1,-1)
    for host in (-1,1):
        mask=(~outside)&(bank==host)
        if not mask.any():continue
        E=np.column_stack((np.full(int(mask.sum()),r.lab_clock(s)),x[mask]))
        now,X,J,H=r.inverse(E,host)
        if _peak(now-s)>5.e-14 or _peak(J[:,0,1:])>2.e-13:
            raise ValueError('non-simultaneous exterior receiver needs a history')
        u,d=_read(grid,X@grid.inv[1:,1:],True,graph)
        g[mask],dg[mask]=at.pullback(u,d,grid.inv@J,
                                    np.einsum('ij,njkl->nikl',grid.inv,H))
    return g,dg,dict(disk=0,exterior=int(outside.sum()),collar=int((~outside).sum()))


class Boundary:
    """Eliminate the incoming characteristic's ghost value in the wave RHS.

    The normal component of the outward null velocity is c_plus. The
    other branch has speed c_minus<0. Replace the ghost in the centered
    second derivative by the specified incoming field v+c_plus*du/dn
    (including tangential shift). Its coefficient is -2*c_minus/h.
    The ordinary centered tangential Laplacian remains. Each face owns
    one normal term, including at corners. Outgoing radiation is free.
    """
    def __init__(self,shape,h):
        self.shape=tuple(map(int,shape))
        if len(shape)!=3 or min(shape)<3 or not 0.<h<math.inf:raise ValueError('invalid patch')
        self.h=h
        mask=np.ones(shape,bool)
        mask[1:-1,1:-1,1:-1]=False
        self.edge=mask
        self.ids=p=np.flatnonzero(mask)
        z=np.argwhere(mask)
        sign=(z==np.array(shape)-1).astype(int)-(z==0)
        steps=np.array([shape[1]*shape[2],shape[2],1])
        self.side=sign.T.copy()
        self.left=L=np.where(self.side<0,0,-steps[:,None])
        self.right=R=np.where(self.side>0,0,steps[:,None])
        self.inv=1./(h*(1.+(self.side==0)))

    def rhs(self,u,ut,G,parent):
        """Compute only the boundary acceleration in native length units."""
        h=self.h
        p,L,R=self.ids,self.left,self.right
        field=u.reshape(-1,4,4)
        rate=ut.reshape(-1,4,4)
        def scale(f,x):return f[:,None,None]*x
        _,inv,beta,a2,_=mat._metric(G[self.edge])
        principal=a2[:,None,None]*inv-mat._outer(beta,beta)
        U,V=field[p],rate[p]
        du=np.empty((len(p),3,4,4))
        # At an edge a normal direction of one face is tangential on
        # another. Only the former uses the ghost-elimination slope.
        tangent=np.empty_like(du)
        acc=np.zeros_like(U)
        for i in range(3):
            a,b=p+L[i],p+R[i]
            du[:,i]=scale(self.inv[i],field[b]-field[a])
            acc+=scale(2.*beta[:,i]*self.inv[i],rate[b]-rate[a])
            interior=self.side[i]==0
            tangent[:,i]=du[:,i]
            corner=(~interior)&(np.count_nonzero(self.side,axis=0)>1)
            step=(L[i]+R[i])[corner]
            flat=p[corner]
            tangent[corner,i]+=scale(self.side[i,corner]/(2.*h),
                (field[flat]-field[flat+step])+(field[flat+2*step]-field[flat+step]))
            acc[interior]+=scale(principal[interior,i,i]/h**2,
                (field[a[interior]]-U[interior])+(field[b[interior]]-U[interior]))
            for j in range(i):
                if not principal[:,i,j].any():continue
                delta=(field[b+R[j]]-field[a+R[j]])-(field[b+L[j]]-field[a+L[j]])
                acc+=scale(2.*principal[:,i,j]*self.inv[i]*self.inv[j],delta)
        incident=mismatch=drive=0.
        for i in range(3):
            nodes=self.side[i]!=0
            n=self.side[i,nodes]
            a=np.sqrt(a2[nodes]*inv[nodes,i,i])
            b=n*beta[nodes,i]
            if not (a>abs(b)).all():
                raise ArithmeticError('fine boundary is not timelike')
            ray=(n*a/inv[nodes,i,i])[:,None]*inv[nodes,i,:]-beta[nodes]
            def char(v,grad):
                return v+np.einsum('ni,niab->nab',ray,grad)
            source=char(parent[nodes,0],parent[nodes,1:])
            slopes=tangent[nodes]
            slopes[:,i]=du[nodes,i]
            err=source-char(V[nodes],slopes)
            weight=2.*(a+b)/h
            acc[nodes]+=scale(weight,err)
            incident=max(incident,_peak(source))
            mismatch=max(mismatch,_peak(err))
            drive=max(drive,_peak(scale(weight,source)))
        return acc,dict(incident=incident,characteristic_error=mismatch,drive=drive)


class _Patch:
    def __init__(self,interval,c):
        self.interval,self.c=interval,c
        self.start=c.t
        self.half=.5*interval.ds*(1. if c.mesh.tangent else c.pair.gamma)
        self.b=Boundary(c.xyz.shape[:3],c.mesh.dx)
        self.x=c.xyz[self.b.edge]
        self.u0,self.d0,count=self.read()
        self.report=dict(sites=len(self.x),start=count,calls=0,predicted_calls=0,
                         incoming_start=_peak(self.d0),metric_start=_peak(self.u0))

    def read(self):
        f=self.interval
        u,d,count=sample(f.grid,self.c,self.x,disk=f.disk,exterior=f.exterior)
        if not np.isfinite(u).all() or not np.isfinite(d).all():
            raise ArithmeticError('nonfinite field exchange')
        return u,d,count

    def midpoint(self):
        u,self.dm,count=self.read()
        self.report.update(midpoint=count,incoming_mid=_peak(self.dm),metric_mid=_peak(u))
        self.cold=not (self.d0.any() or self.dm.any())

    def apply(self,c,t,u,ut,G,acc):
        if c is not self.c:raise ValueError('wrong fine grid')
        if t<self.start or t>self.start+2.*self.half:
            raise ValueError('outside the current coupled step')
        mid=self.start+self.half
        if t==self.start:d=self.d0
        elif t==mid:d=self.dm
        else:
            # Explicit linear dense prediction from two measured jets.
            # Second-order values beyond the midpoint are audited against
            # the completed endpoint. No temporal state is overwritten.
            if t>mid:self.report['predicted_calls']+=1
            d=self.d0+((t-self.start)/self.half)*(self.dm-self.d0)
        a,stats=self.b.rhs(u,ut,G,d)
        acc[self.b.edge]=a
        self.report['calls']+=1
        for k,v in stats.items():self.report[k]=max(self.report.get(k,0.),v)

    def audit(self):
        u,d,count=self.read()
        self.report.update(end=count,metric_end=_peak(u),incoming_end=_peak(d),
            prediction_metric_error=_peak((u-self.u0)-2.*self.half*self.dm[:,0]),
            prediction_jet_error=_peak((d-self.dm)-(self.dm-self.d0)))


class Interval:
    """Stage-local fine boundaries. Only the ordinary synchronized states persist."""
    def __init__(self,grid,children,ds,*,disk=None,exterior=None):
        self.grid,self.disk,self.exterior=grid,disk,exterior
        self.s,self.ds=grid.s,float(ds)
        if not (0.<ds<math.inf and self.s<self.s+.5*ds<self.s+ds):
            raise ValueError('need a resolved coupled interval')
        self.patches=[]
        self.live=self.done=False
        for c in children:
            if getattr(c,'feedback',None) is not None or any(x.c is c for x in self.patches):
                raise ValueError('duplicate feedback')
            volume._same(self.s,volume._clock(grid.rim,c))
            self.patches.append(_Patch(self,c))

    def midpoint(self,goals=None):
        if self.live or self.done:raise ValueError('duplicate midpoint')
        volume._same(self.grid.s,self.s+.5*self.ds)
        for j,p in enumerate(self.patches):
            if p.c.t!=p.start:raise ValueError('fine grid already advanced')
            if goals is not None:
                # Match precisely the half-step arithmetic of Flight.
                # gamma*(s+ds) - gamma*s can differ from gamma*ds.
                half=.5*(goals[j]-p.start)
                volume._same(p.half,half)
                if not half>0.:raise ValueError('unresolved native interval')
                p.half=half
            p.midpoint()
        for p in self.patches:
            p.c.feedback=p
            p.c.flow=None
        self.live=True

    def close(self):
        if self.live:
            for p in self.patches:
                p.c.feedback=p.c.flow=None
            self.live=False
        self.done=True
        return [p.report for p in self.patches]

    def audit(self):
        if not self.done:raise ValueError('feedback is still live')
        volume._same(self.grid.s,self.s+self.ds)
        for p in self.patches:
            volume._same(self.grid.s,volume._clock(self.grid.rim,p.c))
            p.audit()
        return [p.report for p in self.patches]
