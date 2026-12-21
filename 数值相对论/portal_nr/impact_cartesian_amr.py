"""Aligned 2:1 Cartesian refinement of synchronized portal chart arrays.

lo and hi are inclusive parent *node* indices. Fine arrays include
their own halo. No reslicing or boost is performed at a level change.
Values and time derivatives must already refer to the same common s.
When requires_halo is true the parent values must include the fixed
atlas exchange, and load restriction precedes its transpose.
"""
from copy import copy
from itertools import product
import numpy as np
from scipy.ndimage import maximum_filter,binary_dilation


def _triple(x):
    a=np.broadcast_to(np.asarray(x),(3,))
    if not np.issubdtype(a.dtype,np.integer):raise ValueError('need integer indices')
    return a.astype(np.int64)


def _slopes(n):
    """Shared nodal slopes exact on cubics, including at either end."""
    w=min(n,5)
    D=np.zeros((n,n))
    for i in range(n):
        k=max(0,min(n-w,i-w//2))
        offsets=np.arange(k,k+w,dtype=float)-i
        D[i,k:k+w]=np.linalg.solve(offsets**np.arange(w)[:,None],np.eye(w)[1])
    return D


def _weights(n,x,order):
    # x includes both cell endpoints. At a node the value is exactly
    # the donor, not an average of incident faces.
    i=np.minimum(np.floor(x).astype(np.int64),n-2)
    if np.any((x<0.)|(x>n-1)):raise ValueError('outside the parent stencil')
    t=(x-i)[:,None]
    E=np.eye(n)
    if order==1:return (1.-t)*E[i]+t*E[i+1]
    D=_slopes(n)
    return ((1.-t)**2*((1.+2.*t)*E[i]+t*D[i])
            +t*t*((3.-2.*t)*E[i+1]+(t-1.)*D[i+1]))


def _apply(data,matrices):
    out=data
    for axis,matrix in enumerate(matrices):
        out=np.moveaxis(np.tensordot(matrix,out,axes=(1,axis)),0,axis)
    return np.ascontiguousarray(out)


def _slice(lo,hi):
    return tuple(slice(int(i),int(j)+1) for i,j in zip(lo,hi))


def _available(field,use_halo):
    if not use_halo:return field.active
    return getattr(field,'_amr_needed',getattr(field,'needed',field.active))


def ensure_collar(run):
    """Declare the additional corner rows which borrow() can request.

    The fixed collar has a 27-point support operator. Its normal GH
    stencil omits the eight triple diagonals. Do not populate the full
    collar or alter any live state. Only a selected patch will incur
    the extra interpolation, including at a restored level.
    """
    f=run.fields[0]
    if f.chart!=0 or not getattr(run.graph,'product',False):
        raise ValueError('need a fixed synchronized collar')
    if not hasattr(f,'_amr_needed'):
        f._amr_needed=f.needed|binary_dilation(f.active,np.ones((3,3,3),bool))
    return f._amr_needed


def borrow(run,states,patches):
    """Exchange one parent endpoint and fill only missing patch donors.

    Keeps the public coarse states and every anchor field unchanged.
    The second component remains relative to the parent's own V, so
    f.V + returned_W is the exchanged full derivative even at a deep
    point whose parent V is absent.
    """
    pairs=run.graph.exchange(states)
    selected=[p for p in patches if p.chart==0]
    if not selected:return pairs
    f=run.fields[0]
    key=tuple((tuple(p.lo),tuple(p.hi),p.width) for p in selected)
    saved=getattr(f,'_amr_rows',None)
    if saved is None or key!=saved[0]:
        need=np.zeros_like(f.active)
        for p in selected:need[p.donor]=True
        mask=need&~f.needed
        ops=copy(run.graph)._extension(mask) if mask.any() else []
        offset=-f.V[mask]
        if ops:
            refs=[(a.V,a.V) for a in run.fields]
            for op in ops:
                if len(op.dst):offset[op.dst]+=op.read(refs)[0]
        f._amr_rows=(key,mask,ops,offset)
    _,mask,ops,offset=f._amr_rows
    if ops:
        u,w=pairs[0]
        A=np.empty_like(offset)
        B=offset.copy()
        for op in ops:
            if not len(op.dst):continue
            a,b=op.read(states)
            A[op.dst]=a
            B[op.dst]+=b
        u[mask],w[mask]=A,B
    return pairs


def contact_score(field):
    """Initial label-space footprints of both exterior rim intersections."""
    if field.chart!=0:raise ValueError('expected collar coordinates')
    g=field.site
    p=g.rim.pair
    angle=np.arccos(.5*p.b/p.R)
    period=g.nz*g.dx
    z=period*angle/(2.*np.pi)
    score=np.zeros(field.active.shape)
    for side in (-1,1):
        u=z if side<0 else .5*period-z
        for v in (u,period-u):
            d=(g.xyz-np.array([side*p.a,-p.a,v]))/g.dx
            score=np.maximum(score,np.exp(-.5*np.sum(d*d,axis=-1)))
    return score


def _smooth(t):
    # Quintic partition over one parent interval at each patch edge.
    u=np.where(t>0.,np.where(t<1.,t,1.),0.)
    a=np.where(u<.5,u,1.-u)
    b=a**3*(10.+a*(6.*a-15.))
    return np.where(u<.5,b,1.-b)


class Patch:
    """One nonperiodic Cartesian subgrid. field is a stationary GH Field."""
    def __init__(self,field,lo,hi,*,halo=2,order=3,use_halo=True):
        self.field=field
        self.chart=field.chart
        if self.chart not in (0,1,3):raise ValueError('expected collar, inner disk or common exterior')
        if order not in (1,3):raise ValueError('spatial interpolation order must be 1 or 3')
        if type(halo) is not int or halo<1:raise ValueError('need a GH halo')
        self.order,self.width=order,halo
        self.lo,self.hi=_triple(lo),_triple(hi)
        size=self.hi-self.lo
        if np.any(size<1):raise ValueError('empty Cartesian patch')
        self.h=self.dx=.5*field.h
        self.start=2*self.lo-halo
        self.stop=2*self.hi+halo
        self.shape=tuple(map(int,self.stop-self.start+1))
        first=self.start//2
        last=(self.stop+1)//2
        self.parent_shape=tuple(field.active.shape)
        if np.any(first<0) or np.any(last>=self.parent_shape):
            raise ValueError('fine halo exceeds parent bounds')
        self.donor=_slice(first,last)
        if not field.active[_slice(self.lo,self.hi)].all():
            raise ValueError('fine interior crosses a parent excision')
        self.requires_halo=not bool(field.active[self.donor].all())
        if not _available(field,use_halo)[self.donor].all():
            raise ValueError('missing parent donor for fine halo')
        self.origin=np.asarray(field.site.origin)+self.h*self.start
        axes=[np.arange(n) for n in self.shape]
        self.xyz=self.origin+self.h*np.stack(np.meshgrid(*axes,indexing='ij'),axis=-1)
        self.interior=(slice(halo,-halo),)*3
        self.active=np.zeros(self.shape,bool)
        self.active[self.interior]=True
        self.halo=~self.active
        self.weight=np.ones(self.shape)
        # On the collar a ridge may coincide with the last active
        # parent plane. Start the smooth partition at the adjacent
        # fine ghost. No ghost acquires nonzero weight.
        self._lip=int(self.chart==0)
        for i,z in enumerate(axes):
            w=_smooth(.5*(np.minimum(z,z[::-1])-halo+self._lip))
            self.weight*=w.reshape(tuple(-1 if j==i else 1 for j in range(3)))
        self.matrices=tuple(_weights(int(b-a+1),.5*(i+start)-a,order)
            for i,start,a,b in zip(axes,self.start,first,last))
        self._reference=None

    def local(self,x):
        """Fine fractional node index, including the halo offset."""
        return (np.asarray(x)-self.origin)/self.h

    def coverage(self,x):
        """Smooth window, identically zero on every fine ghost."""
        q=self.local(x)
        d=np.minimum(q,np.asarray(self.shape)-1.-q)-self.width
        return np.prod(_smooth(.5*(d+self._lip)),axis=-1)

    def reference(self):
        """Initial analytic (G,V,T,Q) in the order expected by GH."""
        if self._reference is None:
            G,V,Q,T=self.field.frame.anchor(self.chart,self.xyz)
            self._reference=(G,V,T,Q)
        return self._reference

    def _local_parent(self,A):
        u=np.asarray(A)
        if u.shape[:3]!=self.parent_shape:raise ValueError('wrong parent array shape')
        return u[self.donor]

    def prolong(self,A):
        """Tensor-product parent-to-child map for arbitrary component axes."""
        return _apply(self._local_parent(A),self.matrices)

    def restrict(self,B,*,active_only=True,out=None):
        """Volume-weighted transpose. Apply any blending weight to B once.

        This is a load map, not nodal state replacement. Cubic support
        may contain signed coefficients. Order one is convex and uses
        exactly the same transpose convention.
        """
        b=np.asarray(B)
        if b.shape[:3]!=self.shape:raise ValueError('wrong fine array shape')
        if active_only:
            a=self.active.reshape(self.shape+(1,)*(b.ndim-3))
            b=np.where(a,b,0.)
        data=_apply(b,tuple(a.T for a in self.matrices))
        shape=self.parent_shape+b.shape[3:]
        if out is None:out=np.zeros(shape,dtype=data.dtype)
        if out.shape!=shape:raise ValueError('wrong parent output shape')
        out[self.donor]+=.125*data
        return out

    def interpolate(self,left,right,t0,t1,t):
        """Cubic Hermite in common time with the full endpoint rates.

        Pass (U,V0+W), not (U,W). At time knots both values are
        direct prolongations and no difference is divided by dt.
        """
        if not (np.isfinite([t0,t1,t]).all() and t0<t1 and t0<=t<=t1):
            raise ValueError('need two synchronized endpoints bracketing t')
        if t==t0 or t==t1:
            a,b=left if t==t0 else right
            return self.prolong(a),self.prolong(b)
        a,b,c,d=(self._local_parent(v) for v in (*left,*right))
        h=t1-t0
        u=(t-t0)/h
        r=1.-u
        delta=c-a
        value=a+u*u*(3.-2.*u)*delta+h*u*r*(r*b-u*d)
        rate=6.*u*r*delta/h+r*(1.-3.*u)*b+u*(3.*u-2.)*d
        return _apply(value,self.matrices),_apply(rate,self.matrices)


def compression_score(field,u):
    """Largest change in log directional length across a live edge.

    Compare each coordinate axis with its initial scale before taking
    a difference. No contribution from an azimuthal coordinate rescaling.
    The first and last angular labels are nearest neighbours.
    """
    live=field.active
    score=np.zeros(live.shape)
    length=np.zeros(live.shape+(3,))
    a=field.G.diagonal(axis1=-2,axis2=-1)[live,1:]
    b=u.diagonal(axis1=-2,axis2=-1)[live,1:]
    if not np.all(a+b>0.):raise ArithmeticError('nonpositive squared length')
    length[live]=.5*np.log((a+b)/a)
    for i in range(3):
        edge=live&np.roll(live,1,i)
        if i!=2 or field.chart!=0:np.moveaxis(edge,i,0)[0]=False
        d=np.max(abs(length-np.roll(length,1,i)),axis=-1)
        d[~edge]=0.
        score=np.maximum(score,np.maximum(d,np.roll(d,-1,i)))
    return score


def indicator(field,*,source=None,error=None):
    """Combine each available channel relative to its live peak."""
    live=field.active
    score=np.zeros(live.shape)
    for term in (source,error):
        if term is None:continue
        q=np.asarray(term)
        if q.shape[:3]!=live.shape:raise ValueError('wrong indicator shape')
        value=np.max(abs(q[live]).reshape(int(live.sum()),-1),axis=1)
        if not np.all(np.isfinite(value)):raise ValueError('nonfinite live indicator')
        scale=value.max(initial=0.)
        if scale:score[live]=np.maximum(score[live],value/scale)
    return score


def _sum(A,width):
    """Rectangular sums at all possible lower corners."""
    x=A
    for axis,n in enumerate(width):
        z=np.moveaxis(x,axis,0)
        v=np.empty((len(z)+1,)+z.shape[1:],dtype=x.dtype)
        v[0]=0
        np.cumsum(z,axis=0,out=v[1:])
        x=np.moveaxis(v[n:]-v[:-n],0,axis)
    return x


def select(field,score,*,size=4,maximum=4,halo=2,order=3,threshold=0.,use_halo=True):
    """Pick disjoint patches, allowing a thin Cartesian disk in z.

    Rank by the strongest *interior* hotspot, then the total score
    inside. An occupied boundary alone cannot steal refinement from a
    hotspot whose own window is nonzero. Check every parent donor.
    """
    dims=_triple(size)
    if np.any(dims<2) or type(maximum) is not int or maximum<0 or threshold<0.:
        raise ValueError('invalid refinement budget')
    if type(halo) is not int or halo<1:raise ValueError('need a GH halo')
    live=field.active
    q=np.asarray(score,dtype=float)
    if q.shape!=live.shape or not np.isfinite(q[live]).all():raise ValueError('invalid score')
    q=np.where(live&(q>threshold),q,0.)
    peak=q.max(initial=0.)
    if not peak or not maximum:return []
    q/=peak
    p=(halo+1)//2
    blocks=[]
    # Try the requested full size, a shortened axial interval, then
    # narrow strips near chart corners. All retain a central parent node.
    options=[(int(n),2) if n>2 else (2,) for n in dims]
    for choice in product(*options):
        extent=np.array(choice)
        total=extent+1+2*p
        if np.any(total>live.shape):continue
        valid=_sum((~_available(field,use_halo)).astype(np.int32),total)==0
        valid&=_sum((~live).astype(np.int32),extent+1)[(slice(p,-p),)*3]==0
        if not valid.any():continue
        margin=0 if field.chart==0 else 1
        core=extent+1-2*margin
        strong=maximum_filter(q,size=tuple(core),mode='constant')
        start=p+margin+core//2
        score=strong[_slice(start,start+np.array(valid.shape)-1)]
        sums=_sum(q,core)[(slice(p+margin,-p-margin),)*3]
        eligible=valid&(score>0.)
        if not eligible.any():continue
        ids=np.argwhere(eligible)
        # Compare candidates at a common normalization. Otherwise an
        # isolated point would always choose the smallest possible box.
        norm=np.prod(dims)
        center=tuple((ids+p+extent//2).T)
        rank=(score[eligible]+1.e-4*sums[eligible]/norm
              +1.e-6*q[center]+1.e-7*np.prod(extent)/norm)
        blocks.append((ids+p,extent,rank))
    result=[]
    for _ in range(maximum):
        best=None
        for lo,extent,rank in blocks:
            if not len(rank):continue
            j=int(rank.argmax())
            if rank[j]>0. and (best is None or rank[j]>best[0]):
                best=rank[j],lo[j],lo[j]+extent
        if best is None:break
        _,low,high=best
        result.append(Patch(field,low,high,halo=halo,order=order,use_halo=use_halo))
        for lo,extent,rank in blocks:
            rank[np.all((lo<=high)&(lo+extent>=low),axis=1)]=0.
    return result


def regrid(patches,parent,previous=()):
    """Seed from the parent and preserve every coincident fine interior.

    Inputs and outputs use (U,V) with *full* rates on the same time
    slice. Old halo values are never treated as evolved unknowns.
    """
    out=[]
    for patch in patches:
        pair=tuple(patch.prolong(a) for a in parent)
        for old,prior in previous:
            if old.chart!=patch.chart:continue
            if (old.h!=patch.h or not np.array_equal(old.field.site.origin,patch.field.site.origin)):
                raise ValueError('fine grids do not share a parent lattice')
            lo=np.maximum(old.lo,patch.lo)*2
            hi=np.minimum(old.hi,patch.hi)*2
            if np.any(lo>hi):continue
            a=_slice(lo-patch.start,hi-patch.start)
            b=_slice(lo-old.start,hi-old.start)
            for u,v in zip(pair,prior):u[a]=v[b]
        out.append((patch,pair))
    return out
