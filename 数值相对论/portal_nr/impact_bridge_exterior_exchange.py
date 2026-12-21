"""Overset transfer of the residual metric and its directional time derivative."""
from numba import njit
import numpy as np
from scipy.ndimage import binary_dilation,generate_binary_structure
if __package__:
    from . import impact_bridge_exterior_map as mapping
    from . import impact_bridge_grid as bg
else:
    import impact_bridge_exterior_map as mapping,impact_bridge_grid as bg


def fringe(active,periodic=False):
    stencil=generate_binary_structure(3,2)
    if periodic:
        padded=np.pad(active,((0,0),(0,0),(1,1)),mode='wrap')
        return binary_dilation(padded,stencil)[:,:,1:-1]&~active
    return binary_dilation(active,stencil)&~active


@njit(cache=not __package__)
def _covered(x,origin,h,unsupported):
    # The support of a quadratic spline depends only on its nearest
    # lattice centre. Keep the same tie rule as the material sampler.
    nx,ny,nz=unsupported.shape
    for row in range(len(x)):
        i=int(np.floor((x[row,0]-origin[0])/h+.5))
        j=int(np.floor((x[row,1]-origin[1])/h+.5))
        k=int(np.floor((x[row,2]-origin[2])/h+.5))
        if not (1<=i<nx-1 and 1<=j<ny-1) or unsupported[i,j,k%nz]:
            return False
    return True


@njit(cache=not __package__)
def _off_mesh(stress,active):
    # No dense (nx,ny,nz,4,4) comparison temporary. Most of this
    # transient source is exactly zero, especially for contact impulses.
    off=np.zeros(active.shape,np.bool_)
    for i,j,k in np.ndindex(active.shape):
        if active[i,j,k]:continue
        for m in range(4):
            for n in range(4):
                if stress[i,j,k,m,n]!=0.:
                    off[i,j,k]=True
                    break
            if off[i,j,k]:break
    return off


@njit(cache=not __package__)
def _accumulate(tensor,indices,values):
    # Repeated donors must accumulate in the original row-major order.
    for i in range(len(indices)):
        j=indices[i]
        for m in range(4):
            for n in range(4):
                tensor[j,m,n]+=values[i,m,n]


@njit
def _values(a,b,idx,w,d):
    u=np.zeros((len(idx),4,4))
    v=np.zeros_like(u)
    for i in range(len(idx)):
        for k in range(idx.shape[1]):
            j=idx[i,k]
            for x in range(4):
                for y in range(4):
                    t=a[j,x,y]
                    u[i,x,y]+=t*w[i,k]
                    v[i,x,y]+=b[j,x,y]*w[i,k]+t*d[i,k]
    return u,v


@njit
def _nodes(x,live,periodic):
    """Never interpolate through a hole. Return exact donor weights."""
    ni,nj,nk=live.shape
    index=np.zeros((len(x),8),np.int64)
    weight=np.zeros((len(x),8))
    slope=np.zeros((len(x),8,3))
    valid=np.ones(len(x),np.bool_)
    for m in range(len(x)):
        a,b,c=x[m]
        l=int(np.floor(a))
        n=int(np.floor(b))
        o=int(np.floor(c))
        if l<0 or n<0 or l>=ni-1 or n>=nj-1 or ((o<0 or o>=nk-1) and not periodic):
            valid[m]=False
            continue
        for p in range(8):
            i,j,k=p//4,(p//2)%2,p%2
            I,J,K=l+i,n+j,(o+k)%nk
            if not live[I,J,K]:
                valid[m]=False
                break
            A,B,C=(2*i-1)*(a-l)+1-i,(2*j-1)*(b-n)+1-j,(2*k-1)*(c-o)+1-k
            index[m,p]=(I*nj+J)*nk+K
            weight[m,p]=A*B*C
            slope[m,p,0]=(2*i-1)*B*C
            slope[m,p,1]=(2*j-1)*A*C
            slope[m,p,2]=(2*k-1)*A*B
    return valid,index,weight,slope


class Transfer:
    def __init__(self,src,dst,idx,w,grad,J,D,dx):
        self.src,self.dst,self.idx,self.w=src,dst,idx,w
        self.J,self.D=J,D
        self.advect=np.einsum('nkj,nj->nk',grad,J[:,1:,0])/dx

    def read(self,pairs):
        a,b=pairs[self.src]
        u,v=_values(a.reshape(-1,4,4),b.reshape(-1,4,4),self.idx,self.w,self.advect)
        J=self.J
        V=mapping.at.tensor(v,J)
        if self.D is not None:
            extra=self.D.swapaxes(-2,-1)@u@J
            V+=extra+extra.swapaxes(-2,-1)
        return mapping.at.tensor(u,J),V


def _collar_points(g,s,P,side):
    """Recover native collar points, including a material-side ghost."""
    rim=g.rim
    p=rim.pair
    y=P.copy()
    y[:,0]-=side*.5*p.b
    y[:,2]-=side*mapping.W(rim,s,y[:,1])
    rad=np.hypot(y[:,0],y[:,1])-p.R
    ok=(rad<0.)|(np.hypot(rad,y[:,2])>=p.a)
    x=np.empty_like(y)
    if ok.any():
        u,v,w,_=bg.bridge.cartesian.inverse((1-side[ok])//2,*(y[ok].T/rim.h),rim.D)
        x[ok]=rim.h*np.column_stack((u,v,w))
    for m in (-1,1):
        mask=(side==m)&~ok
        if not mask.any():continue
        T,Z=mapping.jets(rim,s,P[mask,2],P[mask,1],P[mask,0])[0]
        E=np.column_stack((T,P[mask,:2],Z))
        c,X,*_=rim.inverse(E,m)
        if np.max(abs(c-s))>1.e-13:raise ValueError('incompatible material clock')
        x[mask]=X
    return x


def _identity(n):return np.broadcast_to(np.eye(4),(n,4,4))


class Graph:
    """Every stencil halo has a single donor on the current physical slice."""
    def __init__(self,e,s,*,fixed=None):
        self.e=e
        self.s=s
        self.sites=(e.grid,e.disk,e.outward,e)
        g,d,o,_=self.sites
        r=g.rim
        W=mapping.W(r,s)
        self.W=W
        if W<mapping.limit(r):raise ValueError('opposite time shoulders have met the chart boundary')
        # The Eulerian owner may change. These masks never delete a
        # material label or duplicate a fine contact impulse.
        A=e.ring_distance<=e.outer
        width=mapping.W(r,s,e.ring_y)
        live=e.ring_height>=-width-.17*(e.outer-e.ring_distance)
        # Both shoulders move during a shared RK interval. Reserve
        # the exact sweep up to dx/16, or to the end of this chart
        # if it comes first. The dual support chart permits W<shoulder.
        # Reserving a fictitious sweep *past* that point discards
        # valid incident axial planes just before the shoulders meet.
        sweep=min(r.pair.gamma**2*r.pair.v*g.dx/16.,W-mapping.limit(r))
        edge=r.atlas.shoulder+2.*sweep
        if r.slicing is not None:
            # Opposite mouth is absent beyond the lateral transition.
            far=np.sign(g.xyz[...,0])*e.ring_x>=mapping.lateral(r)[1]
            live=live|far
        A=A&live&~g.halo
        if r.slicing is not None:
            # Test the actual mixed-derivative footprint. A neighbour in
            # phi can be on a different part of the transverse time ramp.
            excluded=(e.ring_height+2.*width<edge)&~far
            safe=~(excluded|fringe(excluded,True))
            # At a corner of the core and a moving shoulder, also
            # retain the same-clock neighbours required to interpolate
            # the first curved-core halo. Their *own* halo may need
            # retiming; only permit this on the opposite inner disk.
            core=np.broadcast_to(~e.ring_valid,A.shape)
            # A radial stencil on the inner throat at xi=0 straddles
            # the two *connected* signs of x. Neither sign can be
            # dropped simply because its next axial neighbour needs
            # retiming. Protect the common disk trace as well.
            cut=(abs(g.xyz[...,0])<g.dx)&(g.xyz[...,1]<-r.pair.a)
            critical=excluded&fringe(core|cut,True)
            if mapping.overlap(r):critical|=excluded&cut
            if critical.any():
                radius=np.hypot(e.ring_x+np.sign(g.xyz[...,0])*r.pair.b*.5,e.ring_y)
                unsafe=excluded&(radius>=r.pair.R)
                if not mapping.overlap(r):
                    unsafe|=excluded&(e.ring_height>-r.atlas.shoulder)
                safe|=~excluded&~fringe(unsafe,True)&fringe(critical,True)
            A&=safe
            # The regular curved core has no valid laboratory image.
            # Retain it and re-slice those *neighbours* of it that have
            # already entered the clock shoulder of the other disk.
            A|=~e.ring_valid&~g.halo
        F=[]
        for src in (d,o):
            z=abs(src.xyz[...,2])
            gap=mapping.W(r,s,src.xyz[:1,:,:1,1])
            use=src.active&(z<=e.outer)&((z<=gap+.5*g.dx)|src.outward)
            if r.slicing is not None and not src.outward:
                excluded=np.broadcast_to(z>2.*gap-edge,z.shape)
                if mapping.overlap(r):
                    # Axial halo cells use the common exterior clock.
                    # The cut itself is still exactly on its original
                    # event for 2W >= shoulder, even if both neighbours
                    # already meet the opposite transition.
                    beyond=z>=2.*gap-2.*sweep
                    use&=(~excluded|(z==0.))&~(beyond|fringe(beyond))
                else:use&=~(excluded|fringe(excluded))
            F.append(use)
        M=e.vacuum(s) if fixed is None else fixed[3]
        self.active=(A,*F,M) if fixed is None else fixed
        A,*F,M=self.active
        self.search=None
        self.lift_search=None
        self.targets=(fringe(A,True),fringe(F[0]),fringe(F[1]),fringe(M))
        self.disk_halo=None
        if mapping.overlap(r):
            gap=mapping.W(r,s,d.xyz[:1,:,:1,1])
            z=abs(d.xyz[...,2])
            relevant=z+r.atlas.shoulder>2.*gap
            if (F[0]&relevant).any():raise ValueError('disk centre reached the opposite shoulder')
            mask=self.targets[1]&relevant
            if (mask&(z>=2.*gap)).any():raise ValueError('axial halo crossed the opposite disk')
            if mask.any():self.disk_halo=mask
        if __package__:from . import impact_bridge_exterior_inset as inset
        else:import impact_bridge_exterior_inset as inset
        self.retimed=np.zeros_like(A)
        if r.slicing is not None:
            self.retimed=self.targets[0]&(e.ring_height+2.*width<r.atlas.shoulder)&~far
        self.edges=[]
        for dest,mask in enumerate(self.targets):
            retime=dest==0 and self.retimed.any()
            x=self.sites[dest].xyz[mask&~self.retimed if retime else mask]
            if dest==0:P,C,_=mapping.collar(g,s,x@g.basis[1:,1:])
            elif dest in (1,2):P,C,_=mapping.disk(self.sites[dest],s,x)
            else:P,C=x,_identity(len(x))
            edges=self.plan(P,C,dest)
            if retime:
                which=self.retimed[mask]
                extra=inset.extension(self,self.retimed)
                for op in edges:op.dst=np.flatnonzero(~which)[op.dst]
                for op in extra:op.dst=np.flatnonzero(which)[op.dst]
                edges+=extra
            self.edges.append(edges)
        # The material B-spline also needs Eulerian points behind a
        # trimmed GH boundary. These are gathered at actual events of
        # the opposite disk, never used as extra PDE evolution cells.
        i=slice(g.guard-1,1-g.guard)
        self.deep=np.zeros_like(A)
        self.deep[i,i]=~(A|self.targets[0])[i,i]
        self.inset=inset.extension(self,self.deep) if self.deep.any() else []
        self.clock=inset.Material(self) if self.inset or self.retimed.any() else None
        if __package__:from . import impact_topology as topology
        else:import impact_topology as topology
        self.weight_error=topology.seams(self)

    def plan(self,P,C,dest,*,dC=None):
        e,s=self.e,self.s
        g=e.grid
        r=g.rim
        p=r.pair
        todo=np.ones(len(P),bool)
        edges=[]
        def add(k,m,x):
            src=self.sites[k]
            q=(x-src.origin)/src.dx
            valid,idx,weight,slope=_nodes(q,self.active[k],k==0)
            if not valid.any():return
            j=np.flatnonzero(m)[valid]
            y=x[valid]
            if k==3:B,H=_identity(len(j)),None
            elif k==0:
                R,B,H=mapping.collar(g,s,y@g.basis[1:,1:],side=side[j])
            else:R,B,H=mapping.disk(src,s,y)
            if k!=3 and np.max(abs(P[j]-R))>2.e-12:raise ValueError('different spatial events')
            J,D=mapping.transition(B,H,C[j])
            if dC is not None:
                moved=np.linalg.solve(B,dC[j])
                D=moved if D is None else D+moved
            edges.append(Transfer(k,j,idx[valid],weight[valid],slope[valid],J,D,src.dx))
            todo[j]=False
        if dest!=3:add(3,todo,P)
        gap=mapping.W(r,s,P[:,1])
        # Under the same affine clock, the opposite bank may own an
        # overlapping Cartesian point. Prefer the receiver's half space.
        for image in (1,-1):
            if not todo.any():break
            side=image*np.where(P[:,2]>=0.,1,-1)
            U=side*P[:,2]-gap
            X=P.copy()
            X[:,0]-=side*.5*p.b
            X[:,2]=side*U
            rho=np.hypot(X[:,0],X[:,1])
            d=np.hypot(np.maximum(0.,rho-p.R),U)
            valid=(np.ones(len(P),bool) if image==1 else
                   (abs(P[:,2])<=gap-r.atlas.shoulder))
            if image==1 and mapping.overlap(r):
                # Ordinary collar/disk interpolation only maps a point
                # whose opposite bank contributes no clock correction.
                valid=(side*P[:,2]+gap>=r.atlas.shoulder)|(side*P[:,0]>=mapping.lateral(r)[1])
            if image<0 and r.slicing is not None:
                valid|=side*P[:,0]>=mapping.lateral(r)[1]
            for i in (1,2):
                m=todo&valid&(rho<self.sites[i].radius)&((U>0.)==(i==2))
                if m.any():add(i,m,X[m])
            m=todo&valid&(rho>0.)&(d<=e.outer+2.*g.dx)&((d>=p.a)|(rho<p.R)|(abs(U)>r.atlas.core))
            if m.any():
                v=_collar_points(g,s,P[m],side[m])
                at_cut=U[m]==0.
                if dest in (1,2):v[at_cut,1]=(1 if dest==2 else -1)*abs(v[at_cut,1])
                add(0,m,v@g.inv[1:,1:])
        if todo.any():
            q=np.flatnonzero(todo)
            if __package__:from .impact_bridge_exterior_corner import Corner
            else:from impact_bridge_exterior_corner import Corner
            first=Corner(self,P[q],C[q],q,dC=None if dC is None else dC[q],
                         partial=mapping.overlap(r))
            if len(first.dst):edges.append(first)
            # Only receivers without a same-sheet convex stencil need
            # the larger connected search. Bound its construction memory.
            for start in range(0,len(first.missing),128):
                ids=first.missing[start:start+128]
                edges.append(Corner(self,P[ids],C[ids],ids,connected=True,
                                    inward=dest==1,dC=None if dC is None else dC[ids]))
        return edges

    def exchange(self,pairs):
        fields=[]
        for i,edges in enumerate(self.edges):
            mask=self.targets[i]
            a,b=pairs[i]
            A,B=a.copy(),b.copy()
            U,V=np.empty((mask.sum(),4,4)),np.empty((mask.sum(),4,4))
            for op in edges:
                U[op.dst],V[op.dst]=op.read(pairs)
            A[mask],B[mask]=U,V
            fields.append((A,B))
        return fields

    def support(self,x):
        """Ensure a complete quadratic receiver for arbitrary collar labels."""
        g=self.sites[0]
        if getattr(self,'product',False):
            # On the fixed atlas the inverse query is cheaper: dilate the
            # holes once, then look up only the centres of this marker batch.
            # A new support (including one restored from disk) replaces deep.
            if getattr(self,'_support_mask',None) is not self.deep:
                missing=~(self.active[0]|self.targets[0]|self.deep)
                bad=binary_dilation(missing,np.ones((3,3,1),bool))
                self._unsupported=bad|np.roll(bad,1,axis=2)|np.roll(bad,-1,axis=2)
                self._support_mask=self.deep
            if _covered(x,g.origin,g.dx,self._unsupported):return False
        cells=np.floor((x-g.origin)/g.dx+.5).astype(np.int64)
        if np.any((cells[:,:2]<1)|(cells[:,:2]>=g.size-1)):
            raise ValueError('the moving body requires a wider collar chart')
        cells[:,2]%=g.nz
        seed=np.zeros_like(g.halo)
        seed[tuple(cells.T)]=True
        wanted=binary_dilation(seed,np.ones((3,3,1),bool))
        wanted=wanted|np.roll(wanted,1,axis=2)|np.roll(wanted,-1,axis=2)
        return self.cover(wanted)

    def cover(self,wanted):
        """Activate only previously missing interpolation receivers."""
        missing=wanted&~(self.active[0]|self.targets[0]|self.deep)
        if missing.any():
            deep=self.deep|missing
            ops=self._extension(deep)
            if __package__:from . import impact_topology as topology
            else:import impact_topology as topology
            self.weight_error=max(self.weight_error,topology.check_rows(self,deep,ops))
            self.deep,self.inset=deep,ops
            if not getattr(self,'product',False):
                if __package__:from . import impact_bridge_exterior_inset as inset
                else:import impact_bridge_exterior_inset as inset
                self.clock=inset.Material(self)
            return True
        return False

    def _extension(self,mask):
        if getattr(self,'product',False):
            if __package__:from . import impact_stationary_support as support
            else:import impact_stationary_support as support
        elif __package__:from . import impact_bridge_exterior_inset as support
        else:import impact_bridge_exterior_inset as support
        return support.extension(self,mask)

    def gather(self,collar,pairs,D=None):
        # The precomputed box includes the reference and the full
        # quadratic particle support. Include newly reached cells once
        # either moving phase leaves this box. No new vacuum is assumed.
        g=self.sites[0]
        if D is not None and np.max(abs(D))>=.5*g.dx:
            self.support(g.ring.positions(D).reshape(-1,3))
        if not self.inset:return collar
        data=collar.copy()
        block=np.empty((int(self.deep.sum()),4,4))
        for op in self.inset:block[op.dst]=op.read(pairs)[0]
        data[self.deep]=block
        return data

    def distribute(self,stress,receiver=0,*,extra=None):
        """Adjoint of metric interpolation in the spatial-volume pairing.

        A particle deposited on a collar or inner-disk ghost couples to
        the live DOFs through the same shapes that supply its metric. Its
        densitized stress therefore has to be scattered in reverse order.
        The volume ratio accounts for independently spaced donor grids.
        """
        if receiver not in (0,1):raise ValueError('expected collar or inner disk')
        g=self.sites[receiver]
        if stress.shape!=g.state[0].shape:raise ValueError('wrong receiver stress shape')
        out={receiver:stress}
        off=_off_mesh(stress,self.active[receiver])
        if not off.any() and extra is None:return out
        halo=self.targets[receiver]
        if receiver==1 and (off&~halo).any():
            raise ValueError('disk stress outside the live and exchanged support')
        out[receiver]=stress.copy()
        out[receiver][off]=0.
        def scatter(i,index,x):
            if not x.any():return
            if i not in out:out[i]=np.zeros_like(self.sites[i].state[0])
            values=(g.dx/self.sites[i].dx)**3*x
            _accumulate(out[i].reshape(-1,4,4),index.ravel(),values.reshape(-1,4,4))
        def send(values,edges):
            for op in edges:
                y=values[op.dst]
                use=np.any(y!=0.,axis=(-2,-1))
                if not use.any():continue
                J=op.J[use]
                x=J@y[use]@J.swapaxes(-2,-1)
                contributions=op.w[use,:,None,None]*x[:,None]
                if isinstance(op,Transfer):
                    scatter(op.src,op.idx[use],contributions)
                else:
                    # Corner.read transforms each donor into the common
                    # frame before forming the weighted tensor sum.
                    raw=np.zeros((op.size,4,4))
                    _accumulate(raw,op.lookup[use].ravel(),contributions.reshape(-1,4,4))
                    for i,j,idx,B in op.readers:
                        scatter(i,idx,B@raw[j]@B.swapaxes(-2,-1))
        if (off&halo).any():send(stress[halo],self.edges[receiver])
        if receiver==1:return out
        if (off&self.deep).any():send(stress[self.deep],self.inset)
        deep=off&~halo&~self.deep
        if deep.any():
            send(stress[deep],self._extension(deep))
        if extra is not None:send(*extra)
        return out
